"""Root-granted saved rest audit; sustained6GiB startup and2GiB reserve."""
import argparse
import json
import subprocess
import time
from pathlib import Path

from dispatch_light import available, own_memory, sha, write

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
BLENDER = 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
SOURCE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_HASH = '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
CANDIDATE = Path('D:/CodexArtBackups/lord-varangian/remaining_actions_r39/existing_actions/rest_actor_v1/Lord_R39_Current_Rest_Actor.blend')
CANDIDATE_HASH = '73cb57ca39b0d62c82bbba17bb31a60e3fe90a2986e533f97f2bcfad14bfa3f6'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--resource-grant', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--log', type=Path, required=True)
    args = parser.parse_args()
    assert args.resource_grant.strip() and args.out.is_absolute() and args.log.is_absolute()
    assert not args.out.exists() and not args.log.exists()
    gate_rows = []
    gate_start = time.monotonic()
    while time.monotonic() - gate_start < 15:
        free = available()
        gate_rows.append(dict(seconds=time.monotonic() - gate_start, available=free))
        assert free >= 6 * 1024**3, ('Root sustained6GiB launch floor', free)
        time.sleep(.5)
    free = available()
    assert free >= 6 * 1024**3, ('Root final6GiB launch floor', free)
    assert sha(SOURCE) == SOURCE_HASH and sha(CANDIDATE) == CANDIDATE_HASH
    deps = [SOURCE, CANDIDATE, OWN / 'audit_rest.py', OWN / 'dispatch_light.py',
            REPO / 'art/lord/varangian_base/arm_reset_r26/guard.py',
            REPO / 'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',
            REPO / 'art/lord/varangian_base/skirt_restore_r29/model_signature.py',
            REPO / 'art/tools/gear_kit.py',
            Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),
            Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v1/rest.json'),
            Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v1/rest.npz'),
            Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/calm_walk/native_probe_v2/BASELINE.json')]
    dependencies = {str(path): sha(path) for path in deps}
    args.log.parent.mkdir(parents=True, exist_ok=True)
    recipe = args.log.with_suffix('.frozen.py')
    assert not recipe.exists()
    recipe.write_bytes((OWN / 'audit_rest.py').read_bytes())
    dependencies[str(recipe)] = sha(recipe)
    command = [BLENDER, '--background', '-t', '2', '--factory-startup',
               '--python-exit-code', '1', '--python', str(recipe), '--', str(args.out)]
    receipt = args.log.with_suffix('.json')
    trace = args.log.with_suffix('.memory.jsonl')
    state = dict(status='RUNNING', resource_grant=args.resource_grant, stage='rest_saved_audit_v1',
                 command=command, launch_free_bytes=free, launch_floor_bytes=6 * 1024**3,
                 sustained_launch_gate_seconds=15, sustained_launch_gate_samples=gate_rows,
                 live_reserve_bytes=2 * 1024**3, monitor_interval_s=.5,
                 priority='BelowNormal;CREATE_NO_WINDOW', dependencies=dependencies,
                 recipe_sha256=sha(recipe), runner_sha256=sha(__file__),
                 completion_scope='Saved protected native rest checks and contact observations; cloth/pixels/author acceptance separate')
    started = time.monotonic()
    reason = None
    with args.log.open('w', encoding='utf-8') as output, trace.open('w', encoding='utf-8') as metrics:
        child = subprocess.Popen(command, cwd=REPO, stdout=output, stderr=subprocess.STDOUT,
                                 creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
        state['pid'] = child.pid
        write(receipt, state)
        while child.poll() is None:
            free = available()
            metrics.write(json.dumps(dict(seconds=time.monotonic() - started, available=free,
                                         child=own_memory(child))) + '\n')
            metrics.flush()
            if free < 2 * 1024**3:
                reason = 'Live2GiB reserve fell'
                break
            if time.monotonic() - started > 600:
                reason = 'Owned600s bound'
                break
            time.sleep(.5)
        if reason:
            child.terminate()
            child.wait(timeout=20)
        state.update(status='FAILED ' + reason if reason else 'NATIVE EXIT0; OUTPUT VALIDATION PENDING'
                     if child.returncode == 0 else 'FAILED native exit', exit_code=child.returncode,
                     elapsed_seconds=time.monotonic() - started,
                     memory_trace=str(trace), memory_trace_sha256=sha(trace))
    drift = [path for path, before in dependencies.items()
             if not Path(path).is_file() or sha(path) != before]
    if drift:
        state.update(status='FAILED frozen input drift', changed_inputs=drift)
    if state['status'] == 'NATIVE EXIT0; OUTPUT VALIDATION PENDING':
        try:
            result = json.loads((args.out / 'RESULT.json').read_text())
            assert result['candidate_sha256'] == CANDIDATE_HASH and result['source_sha256'] == SOURCE_HASH
            assert result['sample_count'] == 181 and result['native_range'] == [240, 420] and result['fps'] == 60
            assert len((args.out / 'PHASES.jsonl').read_text().splitlines()) == 181
            assert sha(args.out / 'PHASES.jsonl') == result['phases_sha256']
            assert sha(args.out / 'ASSETS.json') == result['assets_sha256']
            assert [row['frame'] for row in result['post_action_holds']] == [421, 450, 540]
            assert result['maximum_source_body_pose_error'] < 2e-6
            assert result['maximum_current_arm_basis_error'] < 1e-7 and result['maximum_grasp_matrix_error'] < 2e-5
            state.update(status='COMPLETE saved rest audit stage', result=str(args.out / 'RESULT.json'),
                         result_sha256=sha(args.out / 'RESULT.json'))
        except Exception as exc:
            state.update(status='FAILED output contract', output_error=repr(exc))
    write(receipt, state)
    print(json.dumps(state), flush=True)
    assert state['status'] == 'COMPLETE saved rest audit stage', str(args.log)


if __name__ == '__main__':
    main()
