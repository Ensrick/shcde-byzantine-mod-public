"""Explicitly qualified low-memory continuation; no install or legacy-gate bypass."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / '_work/cataphract-full-variants-20261028'
RUNS = WORK / 'low_memory_pilot_20261029'
CORE = '826179ba507e59334417179da7214797dd2d8a75'
IMPLEMENTATION = 'frozen-all-tiles-clean-cache-v1'
PREVIOUS_VARIATION_SHA256 = '3545c66d3b76aca7957bd5a5919638227372dcb0f2aa705c7d8588ebdafcb8ac'
PRODUCTION_SOURCE = 'b3b3269eddacc85091784d0eda7616125e156d7b'
PRODUCTION_HASHES = {
    'NativeLayer.cs': '9b6c8352512b09078f789847b6c603517484b13027b65e9223c0e415bb17463b',
    'NativeAssets.cs': '3c9083e78e8c5259beb858c13566295a59df05c1ba156574d5852677b2db45a0',
    'AppearanceState.cs': '1a049db7494c380338d42ecc06a121c9ea761df4d9a3c80c4c40b705552fc2c7'}
SOURCE_FILES = ['capture.py', 'cache_capture.py', 'cache_pilot.py', 'policy.py', 'reference.py', 'supervise.py', 'full_driver.py', 'continue_bank.py']


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def pin(path):
    path = Path(path).resolve()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha(path))


def save(path, value, *, exclusive=False):
    path = Path(path)
    if exclusive:
        with path.open('x', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2)
            stream.write('\n')
    else:
        temporary = path.with_suffix(path.suffix + '.new')
        temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
        os.replace(temporary, path)


def source_pins(source_ref):
    assert len(source_ref) == 40 and all(c in '0123456789abcdef' for c in source_ref)
    rows = {}
    for name in SOURCE_FILES:
        path = HERE / name
        relative = path.relative_to(ROOT).as_posix()
        canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', source_ref + ':' + relative])
        assert path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Uncommitted continuation: ' + name
        rows[relative] = hashlib.sha256(canonical).hexdigest()
    return rows


def variation_report(value):
    """V2 accepts the explicit native-repeat model, never a renamed v1 failure."""
    assert value['comparison']['kind'] == 'original-repeat-native-variation'
    report = read(value['comparison']['path'])
    assert report['schema'] == 'cat-native-variation-comparison/2' and report['passed'] is True
    assert report['synthetic'] is False and report['actualProductionDecoderCompositorAndShadow'] is True
    assert report['productionSourceCommit'] == PRODUCTION_SOURCE and report['productionSourceHashes'] == PRODUCTION_HASHES, 'Production decoder source differs'
    assert report['scenarios'] == [
        dict(action='lance_walk', phases=[74, 75], width=384, height=384, groundY=240),
        dict(action='mace_walk', phases=[127], width=384, height=384, groundY=240)]
    assert len(value['manifests']) == 3
    assert len({Path(row['path']).resolve() for row in value['manifests']}) == 3
    for name, row in zip(['original', 'repeat', 'candidate'], value['manifests']):
        actual = report['manifests'][name]
        assert Path(actual['path']).resolve() == Path(row['path']).resolve() and actual['sha256'] == row['sha256'], 'Variation manifest differs: ' + name
    zero = ['rawOriginExtentChanges', 'rawAlphaChanges', 'rawRgbUlpViolations', 'rawTeamUlpViolations',
            'constantTeamChanges', 'coveredDepthViolations', 'illegalCrossings', 'extentChanges',
            'changedColourAlphaBytes', 'changedMaskBytes', 'changedShadowBytes', 'maximumMaskByteDifference']
    bounded = ['maximumRgbUlpDistance', 'maximumTeamUlpDistance', 'maximumDepthDifferenceMm',
               'maximumCrossingOriginalGapMm', 'maximumColourByteDifference']
    for name in ['originalRepeat', 'originalCandidate']:
        arm = report[name]
        assert arm['passed'] is True and arm['packetPairs'] == 1920 and arm['compositions'] == 39744
        assert type(arm['validatedTeamPropagations']) is int and type(arm['rawTeamChanges']) is int and \
               0 <= arm['validatedTeamPropagations'] == arm['rawTeamChanges'], 'Incomplete validated team propagation: ' + name
        assert all(type(arm[field]) is int and arm[field] == 0 for field in zero), 'Illegal native variation: ' + name
        assert all(type(arm[field]) is int and 0 <= arm[field] <= 1 for field in bounded), 'Native one-step bound exceeded: ' + name
    historical = read(value['strictHistoricalComparison']['path'])
    assert historical['schema'] == 'cat-low-memory-comparison/1' and historical['passed'] is False, 'Preserve the failed strict historical comparison'
    assert historical['synthetic'] is False and historical['actualProductionDecoderCompositorAndShadow'] is True
    assert historical['packetPairs'] == 1920 and historical['compositions'] == 39744
    previous_pin = value['previousVariationComparison']
    assert previous_pin['passed'] is False and previous_pin['sha256'] == PREVIOUS_VARIATION_SHA256 and \
           sha(previous_pin['path']) == PREVIOUS_VARIATION_SHA256, 'Preserve the pinned failed model1 comparison'
    previous = read(previous_pin['path'])
    assert previous['schema'] == 'cat-native-variation-comparison/1' and previous['passed'] is False, \
           'Preserve the failed model1 comparison body'


def qualified(path, expected_sha, *, root=ROOT):
    path = Path(path).resolve()
    assert sha(path) == expected_sha, 'Native qualification changed'
    value = read(path)
    assert value['schema'] in ('cat-low-memory-native-qualification/1', 'cat-low-memory-native-qualification/2') and value['passed'] is True and value['core'] == CORE
    version2 = value['schema'] == 'cat-low-memory-native-qualification/2'
    capture_name = 'capture.py'
    if version2:
        assert value['implementation'] == IMPLEMENTATION, 'Unselected capture implementation'
        capture_name = 'cache_capture.py'
    expected = {'runtime/cataphract-low-memory-pilot-20261029/' + n for n in [capture_name, 'policy.py']}
    assert set(value['captureSources']) == expected
    for name, digest in value['captureSources'].items():
        assert hashlib.sha256((root / name).read_bytes().replace(b'\r\n', b'\n')).hexdigest() == digest, 'Qualified capture changed'
    assert value['comparison']['passed'] is True and value['sourceGuards']['passed'] is True and value['memory']['passed'] is True
    assert value['preservation']['passed'] is True
    evidence = ([value['comparison'], value['comparisonInvocation'], value['preservation']['before']] +
                value['manifests'] + value['sourceGuards']['evidence'] + value['memory']['evidence'])
    assert value['manifests'] and value['sourceGuards']['evidence'] and value['memory']['evidence']
    if version2:
        assert value['baselineControls']['passed'] is True and value['baselineControls']['evidence']
        assert value['strictHistoricalComparison']['passed'] is False
        assert value['previousVariationComparison']['passed'] is False
        evidence += value['baselineControls']['evidence'] + [value['strictHistoricalComparison'], value['previousVariationComparison']]
    for row in evidence:
        target = Path(row['path']).resolve()
        assert target.is_relative_to((root / '_work').resolve()), 'Qualification evidence must remain in retained work'
        assert sha(target) == row['sha256'], 'Native qualification evidence changed'
        if version2:
            assert target.stat().st_size == row['bytes'], 'Native qualification evidence size changed'
    assert re.fullmatch('[0-9a-f]{40}', value['qualificationSourceRef'])
    qualifier_names = ['qualify.py', 'reference.py']
    if version2:
        qualifier_names.insert(0, 'qualify_variation.py')
    assert {Path(row['path']).resolve() for row in value['qualificationSources']} == {
        root / 'runtime/cataphract-low-memory-pilot-20261029' / name for name in qualifier_names}
    assert len(value['qualificationSources']) == len(qualifier_names)
    for row in value['qualificationSources']:
        target = Path(row['path']).resolve()
        assert sha(target) == row['sha256'], 'Qualification implementation changed'
        canonical = subprocess.check_output(['git', '-C', str(root), 'show', value['qualificationSourceRef'] + ':' + target.relative_to(root).as_posix()])
        assert target.read_bytes().replace(b'\r\n', b'\n') == canonical
        if version2:
            assert target.stat().st_size == row['bytes'], 'Qualification implementation size changed'
    assert len(value['timing']['phaseSeconds']) == 3 and value['timing']['simultaneousAB'] is False
    assert all(math.isfinite(row['seconds']) and row['seconds'] > 0 for row in value['timing']['phaseSeconds'])
    for key in ['admissionPhysicalGiB', 'admissionCommitGiB']:
        assert math.isfinite(value['memory'][key]) and value['memory'][key] > 4
    if version2:
        variation_report(value)
    return value


def component_groups(keys):
    keys = tuple(keys)
    if len(keys) != 74 or len(set(keys)) != 74:
        raise ValueError('The complete ordered 74 component cases are required')
    return keys[:14], keys[14:44], keys[44:]


def slot_for(phase, face):
    if not isinstance(phase, int) or phase < 0 or not isinstance(face, int) or not 0 <= face < 8:
        raise ValueError('Invalid native phase/facing')
    return phase * 8 + face


def checkpoint_after(phase, writer_counts):
    if len(writer_counts) != 80 or any(count != (phase + 1) * 8 for count in writer_counts.values()):
        raise ValueError('All 80 streams must finish all eight native facings before checkpoint publication')
    return phase + 1


def retry_reason(reason, before, after, exit_code):
    if exit_code == 0 or after <= before or reason not in ('memory-reserve', 'game-or-renderer', 'action-timeout'):
        return None
    return reason


def completed(bank, items):
    total = 0
    for item in items:
        path = bank / item['action'] / 'progress.json'
        if path.exists():
            value = read(path)
            assert value['producer_commit'] == CORE and value['action'] == item['action'] and 0 <= value['phases_done'] <= item['phases']
            total += value['phases_done']
    return total


def verify_closed(bank, item, qualification):
    """Hash a closed action once, then retain small metadata for final closure."""
    import reference
    folder = bank / item['action']
    receipt = read(folder / 'receipt.json')
    recipe = read(folder / 'recipe.json')
    reference.frozen_sources(recipe)
    assert recipe['action'] == item and receipt['producer'] == recipe
    assert receipt['source'] == item and receipt['partial'] is False
    assert receipt['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] is True
    assert 0 <= receipt['maximum_snapshot_error_m'] < 4e-6
    assert receipt['slots'] == item['phases'] * 8 and receipt['phases'] == item['phases']
    progress = read(folder / 'progress.json')
    assert progress['complete'] is True and progress['producer_commit'] == CORE and progress['phases_done'] == item['phases']
    rows = receipt['banks']
    assert len(rows) == 80 and len({row['key'] for row in rows}) == 80
    snapshots = []
    for row in rows:
        assert re.fullmatch(r'[A-Za-z0-9_]+', row['key']) and row['file'] == row['key'] + '.bin'
        assert row['slots'] == item['phases'] * 8
        for path, size, digest in [(folder / row['file'], row['bytes'], row['sha256']),
                                   (folder / (row['file'] + '.idx'), row['index_bytes'], row['index_sha256'])]:
            assert path.stat().st_size == size and sha(path) == digest, 'Closed action changed: ' + str(path)
            stat = path.stat()
            snapshots.append(dict(path=str(path), bytes=stat.st_size, mtime_ns=stat.st_mtime_ns))
    if receipt.get('status') == 'CLOSED_NATIVE_LOW_MEMORY_ACTION_NOT_INSTALLED':
        assert receipt['native_qualification'] == qualification
        policy = receipt['execution_policy']
        assert sha(policy['path']) == policy['sha256']
        attempt = Path(policy['path']).parent
        assert read(attempt / 'DRIVER_END.json')['success'] is True
        assert read(attempt / 'SUPERVISION.json')['exit_code'] == 0
    return dict(receipt=receipt, receipt_pin=pin(folder / 'receipt.json'), files=snapshots)


def attempt_pins(folder):
    return {name: pin(folder / name) for name in ['POLICY.json', 'POLICY_PROGRESS.json', 'POLICY_CLOSED.json',
            'RESUME_TAILS.json', 'DRIVER_END.json', 'SUPERVISION.json'] if (folder / name).is_file()}


def seal_closed(bank, items, verified, ledger, qualification):
    """Native CATV1 layout is unchanged; the new state refuses the old release gate."""
    assert len(items) == len(verified) == 17
    lines, total = ['CATV1'], 0
    for item in items:
        proof = verified[item['action']]
        assert pin(proof['receipt_pin']['path']) == proof['receipt_pin']
        for row in proof['files']:
            stat = Path(row['path']).stat()
            assert (stat.st_size, stat.st_mtime_ns) == (row['bytes'], row['mtime_ns']), 'Closed bank changed after verification'
        receipt = proof['receipt']; canvas = receipt['native_canvas']
        assert len(receipt['banks']) == 80 and len({row['key'] for row in receipt['banks']}) == 80
        lines.append('\t'.join(map(str, ['A', item['action'], item['phases'], item['duration'], canvas['width'], canvas['height'], canvas['pivot_px'][0], canvas['height'] - canvas['pivot_px'][1]])))
        for row in receipt['banks']:
            lines.append('\t'.join(map(str, ['B', item['action'], row['key'], row['bytes'], row['sha256'], row['index_bytes'], row['index_sha256']])))
            total += row['bytes'] + row['index_bytes']
    assert not any((bank / name).exists() for name in ['catalog.tsv', 'catalog.sha256', 'CLOSED.json']), 'Preserve prior catalog/closure'
    with (bank / 'catalog.tsv').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines) + '\n')
    with (bank / 'catalog.sha256').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(sha(bank / 'catalog.tsv') + '\n')
    save(bank / 'CLOSED.json', dict(state='CLOSED_NATIVE_LOW_MEMORY_BANK_NOT_INSTALLED', producer=CORE,
         actions=17, banks=1360, bytes=total, catalog_sha256=sha(bank / 'catalog.tsv'),
         native_qualification=qualification, execution_policy_ledger=pin(ledger),
         release_gate_integration_pending=True, installed=False,
         remaining='Reviewed new-policy release-gate integration, full asset/runtime qualification, locked installation and silent game launch; author review.'), exclusive=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bank', required=True)
    parser.add_argument('--run-root', required=True)
    parser.add_argument('--source-ref', required=True)
    parser.add_argument('--qualification', required=True)
    parser.add_argument('--qualification-sha256', required=True)
    parser.add_argument('--min-physical-gib', type=float, required=True)
    parser.add_argument('--min-commit-gib', type=float, required=True)
    parser.add_argument('--admission-timeout', type=int, default=900)
    parser.add_argument('--output-peak-gib', type=float, default=45)
    args = parser.parse_args()
    quality = qualified(args.qualification, args.qualification_sha256)
    sources = source_pins(args.source_ref)
    for actual, expected in [(args.min_physical_gib, quality['memory']['admissionPhysicalGiB']), (args.min_commit_gib, quality['memory']['admissionCommitGiB'])]:
        assert math.isfinite(actual) and actual >= expected, 'Launch admission cannot undercut measured native qualification'
    assert 0 <= args.admission_timeout <= 7200 and math.isfinite(args.output_peak_gib) and args.output_peak_gib > 1
    bank, run = Path(args.bank).resolve(), Path(args.run_root).resolve()
    assert bank.is_relative_to(WORK) and run.is_relative_to(RUNS) and run != RUNS and run.name.startswith('full_run') and not run.is_relative_to(bank)
    assert (bank / 'STOP').is_file(), 'The old producer must remain explicitly stopped'
    legacy_stop = pin(bank / 'STOP')
    import reference
    from supervise import Windows, conflicts
    inputs = read(reference.FROZEN / 'inputs.json')
    items = inputs['actions']
    assert len(items) == 17
    reference.frozen_sources(read(bank / 'mace_walk/recipe.json'))
    run.mkdir(parents=True, exist_ok=False)
    lock = bank / 'LOW_MEMORY_WRITER_LOCK.json'
    save(lock, dict(pid=os.getpid(), source_ref=args.source_ref, run=str(run), qualification=pin(args.qualification)), exclusive=True)
    state = dict(schema='cat-low-memory-continuation/1', state='STARTING', source_ref=args.source_ref, core=CORE,
                 source_files=sources, native_qualification=pin(args.qualification), started=time.time(), bank=str(bank), attempts=[], installed=False)
    state['legacy_policy_ledger'] = None
    environment = dict(os.environ, PYTHONHASHSEED='0', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2',
                       DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false', DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
    verified = {}
    try:
        state['legacy_policy_ledger'] = pin(bank / 'execution_policy_ledger.json')
        before = completed(bank, items)
        budget = sum(item['phases'] for item in items) - before + len(items)
        api = Windows()
        for item in items:
            if (bank / item['action'] / 'receipt.json').exists():
                verified[item['action']] = verify_closed(bank, item, state['native_qualification'])
        state['retained_closed_actions'] = [value['receipt_pin'] for value in verified.values()]
        command = ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(ROOT.parent / '.storage-maintenance/Invoke-AIStorageMaintenance.ps1'), '-Mode', 'FreeSpace', '-ProtectPath', str(bank), '-RequiredGiB', str(args.output_peak_gib)]
        with (run / 'storage.log').open('xb') as log:
            check = subprocess.run(command, env=environment, stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        assert check.returncode == 0, 'Working storage reserve unavailable'
        for attempt in range(1, budget + 1):
            if (run / 'STOP').exists() or time.time() - state['started'] >= 72 * 3600:
                state['state'] = 'STOP_REQUESTED_OR_72H_BOUND'; break
            assert pin(bank / 'STOP') == legacy_stop, 'Old producer STOP changed; preserve and review'
            assert pin(bank / 'execution_policy_ledger.json') == state['legacy_policy_ledger'], 'Legacy policy ledger changed'
            item = next((v for v in items if v['action'] not in verified), None)
            if item is None:
                state['state'] = 'ALL_ACTIONS_CLOSED_RELEASE_INTEGRATION_PENDING'; break
            began_wait = time.monotonic(); stable = 0
            while True:
                physical, commit = api.memory()
                stable = stable + 1 if not conflicts(api.processes()) and physical >= args.min_physical_gib * 2**30 and commit >= args.min_commit_gib * 2**30 else 0
                if stable >= 5: break
                if (run / 'STOP').exists() or time.monotonic() - began_wait >= args.admission_timeout or time.time() - state['started'] >= 72 * 3600:
                    raise RuntimeError('Qualified admission unavailable or STOP; no child launched')
                save(run / 'ADMISSION.json', dict(physical=physical, commit=commit, stable_samples=stable, action=item['action']))
                time.sleep(2)
            qualified(args.qualification, args.qualification_sha256); assert source_pins(args.source_ref) == sources
            assert time.time() - state['started'] < 72 * 3600
            folder = run / ('attempt_' + str(attempt).zfill(4)); folder.mkdir()
            prior = completed(bank, items)
            command = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe', '--background', '--factory-startup', '-t', '2', '--python-exit-code', '1', '--python', str(HERE / 'full_driver.py'), '--', '--bank', str(bank), '--run-root', str(run), '--attempt-root', str(folder), '--action', item['action'], '--source-ref', args.source_ref, '--qualification', str(Path(args.qualification).resolve()), '--qualification-sha256', args.qualification_sha256]
            record = dict(action=item['action'], argv=command, source_ref=args.source_ref, native_qualification=pin(args.qualification),
                          phase_count_before=prior, started=time.time(), reason=None, initialPhysicalBytes=physical,
                          initialCommitBytes=commit, minimumPhysicalBytes=physical, minimumCommitBytes=commit,
                          peakResidentBytes=0, peakPrivateBytes=0, peakCommitBytes=0,
                          counterScope='Blender parent only; system reserves include helper/private/other-process allocation')
            with (folder / 'stdout.log').open('xb') as stdout, (folder / 'stderr.log').open('xb') as stderr:
                child = subprocess.Popen(command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                record['pid'] = child.pid; start = time.monotonic()
                try:
                    assert api.k.SetProcessAffinityMask(int(child._handle), 49152 if os.cpu_count() >= 16 else 3)
                    with (folder / 'samples.jsonl').open('x', encoding='utf-8') as samples:
                        while child.poll() is None:
                            physical, commit = api.memory(); counters = api.counters(child)
                            if counters is None: break
                            record['peakResidentBytes'] = max(record['peakResidentBytes'], counters['peak_ws'])
                            record['peakPrivateBytes'] = max(record['peakPrivateBytes'], counters['private'])
                            record['peakCommitBytes'] = max(record['peakCommitBytes'], counters['peak_commit'])
                            record['minimumPhysicalBytes'] = min(record['minimumPhysicalBytes'], physical)
                            record['minimumCommitBytes'] = min(record['minimumCommitBytes'], commit)
                            samples.write(json.dumps(dict(seconds=time.monotonic()-start, physical=physical, availableCommit=commit, **counters))+'\n'); samples.flush()
                            if physical < 4*2**30 or commit < 4*2**30: record['reason']='memory-reserve'
                            elif conflicts(api.processes(), child.pid): record['reason']='game-or-renderer'
                            elif time.monotonic()-start > 4*3600: record['reason']='action-timeout'
                            elif (run/'STOP').exists(): record['reason']='stop-requested'
                            elif shutil.disk_usage('C:/').free < 200.25*2**30: record['reason']='disk-reserve'
                            elif bank.drive.upper() != 'C:' and shutil.disk_usage(bank).free < 20.25*2**30: record['reason']='disk-reserve'
                            elif pin(bank/'STOP') != legacy_stop: record['reason']='legacy-stop-changed'
                            if record['reason']: child.terminate(); break
                            time.sleep(1)
                finally:
                    if child.poll() is None: child.terminate()
                    record.update(exit_code=child.wait(timeout=30), finished=time.time(), phase_count_after=completed(bank,items))
                    checkpoint = bank / item['action'] / 'progress.json'
                    record['action_checkpoint'] = read(checkpoint) if checkpoint.exists() else None
                    save(folder/'SUPERVISION.json',record,exclusive=True)
            state['attempts'].append(attempt_pins(folder)); save(run/'STATE.json',state)
            if record['exit_code'] != 0 and not retry_reason(record['reason'], prior, record['phase_count_after'], record['exit_code']):
                state['state']='UNKNOWN_OR_ZERO_PROGRESS_STOPPED'; break
            if record['exit_code'] == 0:
                verified[item['action']] = verify_closed(bank, item, state['native_qualification'])
            elif read(bank / item['action'] / 'progress.json')['phases_done'] == item['phases']:
                state['state']='FINALIZATION_REQUIRES_REVIEW'; break
            state['state']='CONTINUING_VERIFIED_PROGRESS'; save(run/'STATE.json',state)
        else: state['state']='FINITE_ATTEMPT_BUDGET_EXHAUSTED'
        if len(verified) == len(items):
            save(run/'POLICY_LEDGER.json', dict(schema='cat-low-memory-policy-ledger/1', core=CORE,
                 native_qualification=pin(args.qualification), source_ref=args.source_ref, source_files=sources,
                 attempts=state['attempts'], retained_closed_actions=state['retained_closed_actions'],
                 legacy_policy_ledger=state['legacy_policy_ledger'],
                 release_gate_integration_pending=True))
            seal_closed(bank, items, verified, run/'POLICY_LEDGER.json', pin(args.qualification))
            state['state']='CLOSED_NATIVE_LOW_MEMORY_BANK_NOT_INSTALLED'
    except BaseException as error:
        state.update(state='FAILED_REVIEW_REQUIRED', error=repr(error)); raise
    finally:
        state['finished']=time.time(); save(run/'STATE.json',state)
        if not (run/'POLICY_LEDGER.json').exists():
            save(run/'POLICY_LEDGER.json',dict(schema='cat-low-memory-policy-ledger/1',core=CORE,native_qualification=pin(args.qualification),source_ref=args.source_ref,source_files=sources,attempts=state['attempts'],retained_closed_actions=state.get('retained_closed_actions',[]),legacy_policy_ledger=state['legacy_policy_ledger'],release_gate_integration_pending=True))
        assert read(lock)['pid']==os.getpid(); lock.unlink()


if __name__ == '__main__':
    main()
