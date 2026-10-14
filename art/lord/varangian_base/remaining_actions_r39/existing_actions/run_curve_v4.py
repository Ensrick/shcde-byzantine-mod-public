"""One scoped offline numeric curve at a time; never launches Blender."""
import argparse
import json
import subprocess
import time
from pathlib import Path

from dispatch_light import available, own_memory, sha, write

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
PYTHON = 'C:/Users/danjo/AppData/Local/Programs/Python/Python313/python.exe'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--action', choices=('right_diagonal',), required=True)
    parser.add_argument('--attempt', choices=(4,), type=int, default=4)
    parser.add_argument('--recipe-version', choices=(4,), type=int, default=4)
    args = parser.parse_args()
    log = WORK / ('existing_actions/curve_' + args.action + '_v' + str(args.attempt) + '.log')
    result_dir = WORK / ('existing_actions/reachable_' + args.action + '_v' + str(args.recipe_version))
    assert not log.exists() and not result_dir.exists()
    assert available() >= 2.5 * 1024**3, 'Offline reserve gate'
    meta_path = WORK / ('existing_actions/samples_v2/' + args.action + '.json')
    meta = json.loads(meta_path.read_text())
    source_recipe = OWN / ('plan_attack_curve.py' if args.recipe_version == 1
                          else 'plan_attack_curve_v' + str(args.recipe_version) + '.py')
    deps = [source_recipe, OWN / 'run_curve_v4.py', OWN / 'dispatch_light.py', OWN / 'arm_model.py',
            Path(PYTHON),
            Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend'),
            WORK / 'inventory/INVENTORY.json',
            Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),
            REPO / 'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json',
            WORK / 'calm_walk/native_probe_v2/BASELINE.json',
            WORK / 'existing_actions/reachable_right_diagonal_v3/PLAN.json', WORK / 'existing_actions/diagonal_source_world_targets_v5/TARGETS.json',
            meta_path, Path(meta['samples_file']), Path(meta['source'])]
    if args.recipe_version == 4:
        deps.extend([OWN / 'batched_fk.py', OWN / 'attack_batch.py'])
    before = {str(path): sha(path) for path in deps}
    recipe = log.with_suffix('.frozen.py')
    assert not recipe.exists()
    recipe.write_bytes(source_recipe.read_bytes())
    before[str(recipe)] = sha(recipe)
    command = [PYTHON, '-B', str(recipe), '--action', args.action]
    trace = log.with_suffix('.memory.jsonl')
    receipt = log.with_suffix('.json')
    state = dict(status='RUNNING OFFLINE NUMERIC PLANNING ONLY', action=args.action, attempt=args.attempt,
                 recipe_version=args.recipe_version,
                 command=command, dependencies=before, native_scene_open=False,
                 interpreter='System Python3.13 with SciPy1.18; bundled interpreter missing SciPy is retained as failed attempt1',
                 numerical_threads=1, priority='BelowNormal;CREATE_NO_WINDOW',
                 bound_seconds=600, live_free_reserve_bytes=2 * 1024**3,
                 child_RSS_bound_bytes=512 * 1024**2)
    started = time.monotonic()
    reason = None
    with log.open('w', encoding='utf-8') as stdout, trace.open('w', encoding='utf-8') as metrics:
        child = subprocess.Popen(command, cwd=REPO, stdout=stdout, stderr=subprocess.STDOUT,
                                 creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
        state['pid'] = child.pid
        write(receipt, state)
        while child.poll() is None:
            memory = own_memory(child)
            free = available()
            metrics.write(json.dumps(dict(seconds=time.monotonic() - started,
                                         available=free, child=memory)) + '\n')
            metrics.flush()
            if free < 2 * 1024**3:
                reason = 'Live2GiB free reserve fell'
            elif memory.get('working', 0) > 512 * 1024**2:
                reason = 'Owned numeric512MiB RSS bound'
            elif time.monotonic() - started > 600:
                reason = 'Owned600s bound'
            if reason:
                child.terminate()
                child.wait(timeout=20)
                break
            time.sleep(.5)
    drift = [path for path, checksum in before.items()
             if not Path(path).is_file() or sha(path) != checksum]
    state.update(status='FAILED ' + reason if reason else 'RAW NUMERIC OUTPUT VALIDATION PENDING'
                 if child.returncode == 0 else 'FAILED numerical exit',
                 exit_code=child.returncode, elapsed_seconds=time.monotonic() - started,
                 memory_trace_sha256=sha(trace), changed_inputs=drift)
    if drift:
        state['status'] = 'FAILED frozen numeric input drift'
    if state['status'] == 'RAW NUMERIC OUTPUT VALIDATION PENDING':
        try:
            plan = json.loads((result_dir / 'PLAN.json').read_text())
            assert plan['action'] == args.action and plan['native_bounds_unchanged']
            assert plan['entry_terminal_controls_exact'] and plan['source_body_unchanged']
            assert len(plan['rows']) == plan['sample_count'] == meta['sample_count']
            assert plan['recipe_sha256'] == sha(recipe)
            state.update(status='COMPLETE RAW OFFLINE CURVE; refinement/native/geometry/pixels pending',
                         result=str(result_dir / 'PLAN.json'), result_sha256=sha(result_dir / 'PLAN.json'),
                         sample_count=plan['sample_count'])
        except Exception as error:
            state.update(status='FAILED numeric output contract', output_error=repr(error))
    write(receipt, state)
    print(json.dumps(state), flush=True)
    assert state['status'].startswith('COMPLETE RAW OFFLINE CURVE'), str(log)


if __name__ == '__main__':
    main()
