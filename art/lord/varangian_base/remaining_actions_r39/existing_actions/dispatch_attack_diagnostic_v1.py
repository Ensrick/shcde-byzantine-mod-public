"""Exclusive root-granted native diagnostics with exact owned-child cleanup."""
import argparse
import json
import subprocess
import time
from pathlib import Path
from dispatch_light import available, own_memory, sha, write

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions')
NATIVE = Path('D:/CodexArtBackups/lord-varangian/remaining_actions_r39/existing_actions')
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--action', choices=['sweep', 'right_diagonal'], required=True)
    parser.add_argument('--resource-grant', required=True)
    args = parser.parse_args()
    assert args.resource_grant.strip(), 'Explicit root grant required'
    freeze_path = OWN / 'ATTACK_DIAGNOSTIC_V1_FREEZE.json'
    freeze = json.loads(freeze_path.read_text())
    inputs = dict(freeze['sha256'])
    inputs[str(freeze_path)] = sha(freeze_path)
    assert all(sha(path) == expected for path, expected in inputs.items()), 'Frozen native input drift'
    out = NATIVE / ('native_' + args.action + '_diagnostic_v1')
    log = WORK / ('native_' + args.action + '_diagnostic_v1.log')
    assert not out.exists() and not log.exists(), 'Fresh owned output paths required'
    launch_gate = []
    for _ in range(30):
        free = available()
        launch_gate.append(dict(seconds=len(launch_gate) * .5, available=free))
        assert free >= 6 * 1024**3, ('Sustained native 6 GiB launch gate refused', free)
        time.sleep(.5)
    free = available()
    assert free >= 6 * 1024**3
    recipe = log.with_suffix('.frozen.py')
    assert not recipe.exists()
    recipe.write_bytes((OWN / 'build_attack_diagnostic_v1.py').read_bytes())
    inputs[str(recipe)] = sha(recipe)
    command = [str(BLENDER), '--background', '--factory-startup', '-t', '2', '--python-exit-code', '1',
               str(SOURCE), '--python', str(recipe), '--', args.action, str(out)]
    receipt = log.with_suffix('.json')
    trace = log.with_suffix('.memory.jsonl')
    state = dict(status='RUNNING UNACCEPTED native diagnostic', action=args.action,
                 resource_grant=args.resource_grant, command=command, dependencies=inputs,
                 launch_gate_samples=launch_gate, launch_free_bytes=free, launch_floor_bytes=6 * 1024**3,
                 sustained_launch_gate_seconds=15, live_reserve_bytes=2 * 1024**3,
                 priority='BelowNormal;CREATE_NO_WINDOW', threads=2, bound_seconds=600,
                 scope='Strict critical/model/anatomy/grasp gates. Exact original source attachment pairs remain unclassified; preview-only actor is never production/cape/install approval.')
    started = time.monotonic()
    reason = None
    child = None
    monitor_error = None
    try:
        with log.open('w', encoding='utf-8') as output, trace.open('w', encoding='utf-8') as metrics:
            child = subprocess.Popen(command, cwd=REPO, stdout=output, stderr=subprocess.STDOUT,
                                     creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
            state['pid'] = child.pid
            write(receipt, state)
            while child.poll() is None:
                free = available()
                memory = own_memory(child)
                metrics.write(json.dumps(dict(seconds=time.monotonic() - started, available=free, child=memory)) + '\n')
                metrics.flush()
                if free < 2 * 1024**3:
                    reason = 'Live 2 GiB reserve fell'
                    break
                if time.monotonic() - started > 600:
                    reason = 'Owned 600-second bound'
                    break
                time.sleep(.5)
    except BaseException as error:
        monitor_error = repr(error)
        reason = 'Owned monitor/publication failure'
    finally:
        # Use the exact original Popen handle, never a discovered/new PID.
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=20)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=20)
    state.update(status='FAILED ' + reason if reason else 'NATIVE OUTPUT VALIDATION PENDING'
                 if child is not None and child.returncode == 0 else 'FAILED native criterion or process',
                 exit_code=child.returncode if child is not None else None,
                 owned_child_closed=child is None or child.poll() is not None,
                 elapsed_seconds=time.monotonic() - started, monitor_error=monitor_error,
                 memory_trace_sha256=sha(trace) if trace.exists() else None)
    drift = [path for path, expected in inputs.items() if not Path(path).is_file() or sha(path) != expected]
    if drift:
        state.update(status='FAILED frozen native input drift', changed_inputs=drift)
    if state['status'] == 'NATIVE OUTPUT VALIDATION PENDING':
        try:
            result_path = out / 'RESULT.json'
            result = json.loads(result_path.read_text())
            count = 177 if args.action == 'sweep' else 181
            assert result['diagnostic_preview_only'] and result['production_accepted'] is False
            assert result['source_sha256'] == inputs[str(SOURCE)]
            assert result['prekey_samples'] == result['keyed_samples'] == count
            assert result['range'] == [240, 240 + count - 1] and result['fps'] == 60
            assert sha(result['candidate']) == result['candidate_sha256']
            assert Path(result['candidate']).resolve().parent == out.resolve()
            assert [row['frame'] for row in result['actual_terminal_holds']] == [240 + count, 240 + count + 29, 240 + count + 119]
            assert len((out / 'PHASE_OBSERVATIONS.jsonl').read_text().splitlines()) == 2 * count
            state.update(status='COMPLETE UNACCEPTED preview-only native actor; independent saved/contact/pixel review required',
                         result=str(result_path), result_sha256=sha(result_path),
                         candidate=result['candidate'], candidate_sha256=result['candidate_sha256'])
        except Exception as error:
            state.update(status='FAILED native output contract', output_error=repr(error))
    failure = out / 'FAILURE.json'
    if failure.exists():
        failed = json.loads(failure.read_text())
        state.update(native_failure=str(failure), native_failure_sha256=sha(failure),
                     native_error=failed.get('error'), completed_native_phases=failed.get('completed_native_phases'))
    write(receipt, state)
    print(json.dumps({key: state.get(key) for key in ['status', 'pid', 'exit_code', 'owned_child_closed',
                      'elapsed_seconds', 'native_error', 'completed_native_phases', 'candidate', 'candidate_sha256']}), flush=True)
    assert state['status'].startswith('COMPLETE UNACCEPTED'), str(receipt)


if __name__ == '__main__':
    main()
