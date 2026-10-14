"""Bounded owned offline diagnostic; no Blender or source mutations."""
import json
import subprocess
import time
from pathlib import Path
from dispatch_light import available, own_memory, sha, write

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions')
PYTHON = Path('C:/Users/danjo/AppData/Local/Programs/Python/Python313/python.exe')


def main():
    log = WORK / 'diagonal_original_v1.log'
    result_path = WORK / 'DIAGONAL_ORIGINAL_TRANSFORM_DIAGNOSTIC.json'
    assert not log.exists() and not result_path.exists() and available() >= 2.5 * 1024**3
    geometry_path = WORK / 'current_geometry_v1/RESULT.json'
    geometry = json.loads(geometry_path.read_text())
    metadata = WORK / 'samples_v2/right_diagonal.json'
    meta = json.loads(metadata.read_text())
    dependencies = [OWN / 'diagnose_diagonal_original.py', Path(__file__), OWN / 'dispatch_light.py',
                    OWN.parent / 'mapping_review/strict_surface_contacts.py', PYTHON, geometry_path,
                    Path(geometry['surfaces_npz']), metadata, Path(meta['samples_file']),
                    WORK / 'DIAGONAL_TARGET_DIAGNOSTIC.json']
    frozen = {str(path): sha(path) for path in dependencies}
    recipe = log.with_suffix('.frozen.py')
    assert not recipe.exists()
    recipe.write_bytes((OWN / 'diagnose_diagonal_original.py').read_bytes())
    frozen[str(recipe)] = sha(recipe)
    command = [str(PYTHON), '-B', str(recipe)]
    receipt = log.with_suffix('.json')
    trace = log.with_suffix('.memory.jsonl')
    state = dict(status='RUNNING offline original-transform diagnostic', command=command,
                 dependencies=frozen, threads=1, native_scene_open=False,
                 live_reserve_bytes=2 * 1024**3, RSS_bound_bytes=512 * 1024**2, bound_seconds=180)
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
            elif time.monotonic() - started > 180:
                reason = 'Owned 180-second bound'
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
            result = json.loads(result_path.read_text())
            assert result['sample_count'] == len(result['rows']) == 61
            assert result['source_phase_range'] == [0, 30]
            state.update(status='COMPLETE offline diagnostic', result=str(result_path), result_sha256=sha(result_path),
                         source_transform_bad_phases=result['source_transform_bad_phases'])
        except Exception as error:
            state.update(status='FAILED output contract', error=repr(error))
    write(receipt, state)
    print(json.dumps(state), flush=True)
    assert state['status'] == 'COMPLETE offline diagnostic', str(log)


if __name__ == '__main__':
    main()
