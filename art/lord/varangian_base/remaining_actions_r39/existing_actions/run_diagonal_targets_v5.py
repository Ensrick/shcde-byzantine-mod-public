"""Bounded owned source-world target preparation, no Blender launch."""
import json
import subprocess
import time
from pathlib import Path
from dispatch_light import available, own_memory, sha, write

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
PYTHON = Path('C:/Users/danjo/AppData/Local/Programs/Python/Python313/python.exe')


def main():
    log = WORK / 'existing_actions/diagonal_targets_v5.log'
    directory = WORK / 'existing_actions/diagonal_source_world_targets_v5'
    assert not log.exists() and not directory.exists() and available() >= 2.5 * 1024**3
    geometry_path = WORK / 'existing_actions/current_geometry_v1/RESULT.json'
    geometry = json.loads(geometry_path.read_text())
    metadata = WORK / 'existing_actions/samples_v2/right_diagonal.json'
    meta = json.loads(metadata.read_text())
    dependencies = [OWN / 'prepare_diagonal_targets_v5.py', Path(__file__), OWN / 'dispatch_light.py', OWN / 'arm_model.py',
                    OWN.parent / 'mapping_review/strict_surface_contacts.py', PYTHON, geometry_path,
                    Path(geometry['surfaces_npz']), metadata, Path(meta['samples_file']), WORK / 'inventory/INVENTORY.json',
                    WORK / 'calm_walk/native_probe_v2/BASELINE.json',
                    REPO / 'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json',
                    Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')]
    frozen = {str(path): sha(path) for path in dependencies}
    recipe = log.with_suffix('.frozen.py')
    assert not recipe.exists()
    recipe.write_bytes((OWN / 'prepare_diagonal_targets_v5.py').read_bytes())
    frozen[str(recipe)] = sha(recipe)
    command = [str(PYTHON), '-B', str(recipe)]
    receipt = log.with_suffix('.json')
    trace = log.with_suffix('.memory.jsonl')
    state = dict(status='RUNNING offline source-world target preparation', command=command,
                 dependencies=frozen, threads=1, native_scene_open=False,
                 live_reserve_bytes=2 * 1024**3, RSS_bound_bytes=512 * 1024**2, bound_seconds=300)
    started = time.monotonic()
    reason = None
    with log.open('w', encoding='utf-8') as output, trace.open('w', encoding='utf-8') as metrics:
        child = subprocess.Popen(command, cwd=REPO, stdout=output, stderr=subprocess.STDOUT,
                                 creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
        state['pid'] = child.pid
        write(receipt, state)
        while child.poll() is None:
            memory = own_memory(child)
            free = available()
            metrics.write(json.dumps(dict(seconds=time.monotonic() - started, available=free, child=memory)) + '\n')
            metrics.flush()
            if free < 2 * 1024**3:
                reason = 'Live 2 GiB reserve fell'
            elif memory.get('working', 0) > 512 * 1024**2:
                reason = 'Owned 512 MiB RSS bound'
            elif time.monotonic() - started > 300:
                reason = 'Owned 300-second bound'
            if reason:
                child.terminate()
                child.wait(timeout=20)
                break
            time.sleep(.5)
    state.update(status='FAILED ' + reason if reason else 'OUTPUT CONTRACT PENDING' if child.returncode == 0 else 'FAILED worker exit',
                 exit_code=child.returncode, elapsed_seconds=time.monotonic() - started, memory_trace_sha256=sha(trace))
    drift = [path for path, before in frozen.items() if not Path(path).is_file() or sha(path) != before]
    if drift:
        state.update(status='FAILED frozen input drift', changed_inputs=drift)
    if state['status'] == 'OUTPUT CONTRACT PENDING':
        try:
            targets_path = directory / 'TARGETS.json'
            rigid_path = directory / 'DESIRED_RIGID_SURFACES.json'
            targets = json.loads(targets_path.read_text())
            result = json.loads(rigid_path.read_text())
            assert targets['sample_count'] == len(targets['rows']) == result['expected_samples'] == 181
            assert result['samples'] == len(result['rows']) and (result['samples'] == 181 or result['bad_phases'])
            assert result['targets_sha256'] == sha(targets_path)
            assert len(result['actual_equipment_names']) == 9
            state.update(status='COMPLETE desired-target observations; rejected crossing targets' if result['bad_phases'] else
                         'COMPLETE desired-target observations; protected arm solve/native pending',
                         targets=str(targets_path), targets_sha256=sha(targets_path), result=str(rigid_path),
                         result_sha256=sha(rigid_path), bad_phases=result['bad_phases'])
        except Exception as error:
            state.update(status='FAILED output contract', error=repr(error))
    write(receipt, state)
    print(json.dumps(state), flush=True)
    assert state['status'].startswith('COMPLETE '), str(log)


if __name__ == '__main__':
    main()
