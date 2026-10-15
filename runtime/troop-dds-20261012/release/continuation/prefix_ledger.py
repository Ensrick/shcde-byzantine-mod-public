"""PROPOSED, FALSE-ONLY PREPARATION. No execution or acceptance is authorized.

The parser body derives from frozen source69 corpus_native_guard.py lines1697–1929.
Its original complete-ledger acceptance remains untouched. The caller must pin
this module and the supplied exact frozen guard, establish historical quiescence,
validate prefix job/phase order and page eligibility, and validate retained bytes.
This module parses ledger evidence only; it never proves native payload quality,
imports pages, executes fitters, writes ledger bytes, or admits a complete corpus.
"""
import hashlib
import json
import re
from pathlib import Path


def _prefix_rows(stream, cutoff_bytes, require):
    """Read only exact declared bytes; never rewrite or append to the source."""
    consumed = 0
    while consumed < cutoff_bytes:
        raw = stream.readline(min(4 * 1024 ** 2 + 1, cutoff_bytes - consumed))
        require(raw and raw.endswith(b'\n') and len(raw) <= 4 * 1024 ** 2,
                'historical cutoff is truncated, exceeds row cap or splits a line')
        consumed += len(raw)
        yield raw
    require(consumed == cutoff_bytes, 'historical cutoff stream length differs')

def batch_resource_prefix_ledger(guard, path, recipe, expected_bindings, expected_bounds,
                                 expected_scopes, *, cutoffBytes, cutoffSHA256):
    """Replay a declared historical prefix; never accept its whole execution."""
    require = guard.require
    stamp = guard.stamp
    parse_bytes = guard.parse_bytes
    resource_policy = guard.resource_policy
    resource_digest = guard.resource_digest
    resource_upper = guard.resource_upper
    batch_scope_event = guard.batch_scope_event
    batch_phase_context = guard.batch_phase_context
    batch_upper = guard.batch_upper
    BATCH_RESOURCE_MODE = guard.BATCH_RESOURCE_MODE
    TRACE_MEMBERS = guard.TRACE_MEMBERS
    t = guard.t
    require(recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3' and recipe.get('resourceMode') == BATCH_RESOURCE_MODE, 'explicit batch recipe/3 required')
    require(path.stat().st_size <= 256 * 1024 ** 2, 'allocated ledger byte cap exceeded')
    files, directories, inventory_sha = {}, set(), None
    active, leases, settled, header, completed = None, {}, 0, None, False
    mutable, scope, scopes = {}, None, {}
    settled_batches = 0
    prefix = hashlib.sha256(); prefix_bytes = 0
    raw_before = stamp(path)
    require(type(cutoffBytes) is int and 0 < cutoffBytes <= raw_before[1]
            and isinstance(cutoffSHA256, str) and re.fullmatch('[0-9a-f]{64}', cutoffSHA256),
            'historical cutoff byte/hash contract differs')
    last_row = None
    with path.open('rb') as stream:
        for sequence, raw in enumerate(_prefix_rows(stream, cutoffBytes, require)):
            require(0 < len(raw) <= 4 * 1024 ** 2 and raw.endswith(b'\n') and not completed, 'ledger row/footer/size differs')
            row = parse_bytes(raw)
            last_row = row
            require(row.get('event') != 'complete', 'historical prefix must not contain a whole-run footer')
            require(raw == (json.dumps(row, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode(),
                    'ledger serialization/prefix identity differs')
            require(row['sequence'] == sequence and type(row['sequence']) is int, 'ledger sequence missing/duplicate/reordered')
            if sequence == 0:
                require(set(row) == {'event', 'schema', 'policy', 'allocationUnitBytes', 'sequence', 'policySHA256', 'bindings'}
                        and row['event'] == 'header' and row['schema'] == 'troop_dds_allocated_batch_ledger/1', 'ledger initial header differs')
                header = row
                require(type(row['allocationUnitBytes']) is int and 512 <= row['allocationUnitBytes'] <= 16 * 1024 ** 2,
                        'ledger allocation unit differs')
                resource_policy(row['policy'], row['allocationUnitBytes'])
                require(row['policy'] == recipe['diskPolicy'] and row['policySHA256'] == resource_digest(row['policy'])
                        and set(row['bindings']) == {*expected_bindings, 'ownerNonce'}
                        and all(row['bindings'][key] == value for key, value in expected_bindings.items())
                        and re.fullmatch('[0-9a-f]{32}', row['bindings']['ownerNonce']), 'ledger source/policy/owner identity differs')
            else:
                require(row['policySHA256'] == header['policySHA256'] and row['bindings'] == header['bindings'], 'ledger closure identity substituted')
                event = row['event']
                if event in ('fit_scope_begin', 'fit_scope_end'):
                    scope = batch_scope_event(row, active, scope, scopes, expected_scopes, header, mutable)
                    prefix.update(raw); prefix_bytes += len(raw)
                    continue
                previous_mutable = {name: files.get(name) for name in mutable}
                require(event in ('admit', 'observe', 'settle', 'complete', 'mutable_open', 'mutable_close'), 'incomplete/refused/aborted ledger cannot promote')
                if event != 'complete':
                    phase, job, stage = row['phase'], row['job'], row['stage']
                    require(phase in ('shared_tree', 'checkpoint', 'finalizer') and job is None and stage is None
                            or phase in ('job_setup_official', 'page_publish') and isinstance(job, str) and re.fullmatch('[0-9a-f]{64}', job) and stage is None
                            or phase in ('fit_stage_open', 'fit_batch', 'fit_stage_close', 'frame_gate') and isinstance(job, str) and re.fullmatch('[0-9a-f]{64}', job)
                                and type(stage) is int and 0 <= stage <= (3 if phase == 'frame_gate' else 2),
                            'ledger exact phase/job/integral stage grammar differs')
                if event in ('mutable_open', 'mutable_close'):
                    require(active is not None and scope is not None
                            and active['phase'] == row['phase'] == ('fit_stage_open' if event == 'mutable_open' else 'fit_stage_close')
                            and row['stageScopeId'] == scope['stageScopeId'] == active['stageScopeId']
                            and row['job'] == active['job'] and row['stage'] == active['stage']
                            and row['leaseId'] == active['leaseId'], 'mutable cache lacks matching active fit lease')
                    main = 'jobs/' + active['job'] + '/owned-options.sqlite'
                    expected_mutable = {name: {'schema': 'troop_dds_mutable_stage_file/2', 'stageScopeId': scope['stageScopeId'],
                        'maximumBytes': header['policy']['cacheMaximumBytes'] + (0 if name == main else 1024 ** 2)}
                        for name in (main, main + '-journal', main + '-wal', main + '-shm')}
                    if event == 'mutable_open':
                        require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'stageScopeId', 'files', 'sequence', 'policySHA256', 'bindings'}
                                and row['schema'] == 'troop_dds_allocated_batch_ledger/1'
                                and not mutable and row['files'] == expected_mutable, 'mutable open names/caps/ownership differ')
                        mutable = expected_mutable
                        scope['opened'] = True
                        prefix.update(raw); prefix_bytes += len(raw)
                        continue
                    require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'stageScopeId', 'files', 'observed', 'sequence', 'policySHA256', 'bindings'}
                            and mutable == expected_mutable and row['files'] == sorted(expected_mutable), 'mutable close ownership differs')
                    mutable = {}
                    scope['closed'] = True
                observed = row['observed']; delta = observed['inventory']
                require(set(delta) == {'schema', 'previousInventorySHA256', 'inventorySHA256', 'changedFiles',
                            'removedFiles', 'addedDirectories', 'removedDirectories'}
                        and delta['schema'] == 'troop_dds_owned_allocation_delta/1'
                        and delta['previousInventorySHA256'] == inventory_sha, 'ledger inventory chain substituted')
                removed = delta['removedFiles']; added_dirs = delta['addedDirectories']; removed_dirs = delta['removedDirectories']
                for names in (removed, added_dirs, removed_dirs):
                    require(type(names) is list and names == sorted(set(names)), 'delta membership duplicate/order differs')
                    for name in names:
                        if name != '.': t.codec_relative(name)
                require(set(removed) <= set(files) and not set(removed) & set(delta['changedFiles'])
                        and set(removed_dirs) <= directories and not set(added_dirs) & directories
                        and not set(added_dirs) & set(removed_dirs) and '.' not in removed_dirs,
                        'delta removes missing membership or aliases additions')
                for name in removed:
                    require(not (name in mutable and name.endswith('/owned-options.sqlite')), 'active SQLite main removed')
                    del files[name]
                directories.difference_update(removed_dirs); directories.update(added_dirs)
                require('.' in directories, 'owned root directory omitted')
                for name, descriptor in delta['changedFiles'].items():
                    t.codec_relative(name)
                    require(all(type(descriptor[key]) is int and 0 <= descriptor[key] <= 1024 ** 4 for key in ('bytes', 'allocatedBytes')),
                            'delta file allocation/length malformed')
                    if descriptor.get('sha256') is None:
                        require(set(descriptor) == {'bytes', 'sha256', 'allocatedBytes', 'mutableStage', 'mutationStamp'}
                                and name in mutable and descriptor['mutableStage'] == mutable[name]
                                and descriptor['bytes'] <= mutable[name]['maximumBytes']
                                and not name.endswith(('-wal', '-shm')), 'mutable file outside leased exact cache/cap or forbidden WAL/SHM')
                        require(set(descriptor['mutationStamp']) == {'mtimeNs', 'ctimeNs', 'inode', 'device'}
                                and all(type(v) is int and 0 <= v <= 2 ** 128 for v in descriptor['mutationStamp'].values()),
                                'mutable stage mutation stamp malformed')
                        prior = files.get(name)
                        require(not (name.endswith('/owned-options.sqlite') and prior is not None
                                     and descriptor['bytes'] < prior['bytes']), 'mutable main size decrease hidden')
                    else:
                        require(set(descriptor) == {'bytes', 'sha256', 'allocatedBytes'}
                                and re.fullmatch('[0-9a-f]{64}', descriptor['sha256']), 'immutable delta hash malformed')
                    require(files.get(name) != descriptor, 'redundant delta file identity')
                    files[name] = descriptor
                require(len({name.casefold() for name in files}) == len(files)
                        and len({name.casefold() for name in directories}) == len(directories)
                        and not {name.casefold() for name in files} & {name.casefold() for name in directories},
                        'allocation membership aliases/case/type collisions')
                for name, descriptor in files.items():
                    require(not name.endswith(('owned-options.sqlite-wal', 'owned-options.sqlite-shm')), 'forbidden cache WAL/SHM present')
                    if name in mutable:
                        require(descriptor.get('mutableStage') == mutable[name] and descriptor['sha256'] is None,
                                'active mutable cache claims stale immutable hash')
                    else:
                        require('mutableStage' not in descriptor and 'mutationStamp' not in descriptor and isinstance(descriptor['sha256'], str),
                                'mutable classification survives ownership close')
                for name in [*files, *directories - {'.'}]:
                    parents = [parent.as_posix() for parent in Path(name).parents]
                    require(all(parent in directories for parent in parents), 'delta parent directory membership omitted')
                require('RESOURCE_LEDGER.jsonl' in files and files['RESOURCE_LEDGER.jsonl']['bytes'] == prefix_bytes
                        and files['RESOURCE_LEDGER.jsonl']['sha256'] == prefix.hexdigest(), 'ledger observed self-prefix hash/length differs')
                inventory_sha = resource_digest({'files': files, 'directories': sorted(directories)})
                require(delta['inventorySHA256'] == inventory_sha, 'recomputed delta inventory SHA differs')
                unit = header['allocationUnitBytes']; policy = header['policy']
                logical = sum(value['bytes'] for value in files.values())
                allocated = sum(max(value['allocatedBytes'], ((value['bytes'] + unit - 1) // unit) * unit) for value in files.values())
                entries = (len(files) + len(directories)) * policy['directoryEntryReserveBytes']
                derived = {'logicalBytes': logical, 'fileAllocatedBytes': allocated, 'entryReserveBytes': entries,
                           'allocatedBytes': allocated + entries, 'fileCount': len(files), 'directoryCount': len(directories),
                           'allocationUnitBytes': unit}
                require(set(observed) == {*derived, 'freeBytes', 'inventory'} and all(observed[key] == value and type(observed[key]) is int for key, value in derived.items())
                        and type(observed['freeBytes']) is int and observed['freeBytes'] >= policy['reserveBytes'], 'observed allocation/membership/free scalars understate independent inventory')
                if active is not None and event != 'admit':
                    start, upper = active['start'], active['upperBound']
                    for metric, bound_key in (('logicalBytes', 'logicalBytes'), ('allocatedBytes', 'allocatedBytes'), ('fileCount', 'fileSlots'), ('directoryCount', 'directorySlots')):
                        require(observed[metric] - start[metric] <= upper[bound_key], 'active observed growth exceeds lease')
                        active['maximumObserved'][metric] = max(active['maximumObserved'][metric], observed[metric])
                    active['maximumObserved']['freeBytes'] = min(active['maximumObserved']['freeBytes'], observed['freeBytes'])
                    require(observed['allocatedBytes'] + active['reservedBytes'] <= policy['maximumAdditionalBytes']
                            and observed['freeBytes'] >= policy['reserveBytes'] + active['reservedBytes'], 'active quota/reserved free headroom depleted')
                    if active['phase'] == 'fit_batch' and event == 'observe':
                        for name, descriptor in files.items():
                            if name.endswith('/traces.zip'):
                                parent = name.rsplit('/', 1)[0]
                                raw_members = {leaf: files.get(parent + '/' + leaf) for leaf in TRACE_MEMBERS}
                                if all(value is not None and value.get('sha256') is not None and 'mutableStage' not in value
                                       for value in raw_members.values()):
                                    seal = {'archive': {key: descriptor[key] for key in ('bytes', 'sha256')},
                                        'members': {leaf: {'source': parent + '/' + leaf, **{key: value[key] for key in ('bytes', 'sha256')}}
                                                    for leaf, value in raw_members.items()}}
                                    prior = leases[active['leaseId']]['storedTraceSeals'].setdefault(name, seal)
                                    require(prior == seal, 'stored raw/archive coexistence identity changed inside lease')
                if event == 'mutable_close':
                    require(all('mutableStage' not in descriptor and isinstance(descriptor['sha256'], str) for descriptor in files.values()),
                            'mutable close did not seal closed file hashes')
                    prefix.update(raw); prefix_bytes += len(raw)
                    continue
                if event == 'complete':
                    require(set(row) == {'schema', 'event', 'passed', 'settledLeases', 'activeLease', 'activeStageScopeId', 'completedFitScopes', 'settledFitBatches', 'observed', 'sequence', 'policySHA256', 'bindings'}
                            and row['schema'] == 'troop_dds_allocated_batch_complete/1' and row['passed'] is True
                            and active is None and scope is None and not mutable and row['activeLease'] is None
                            and row['activeStageScopeId'] is None
                            and type(row['completedFitScopes']) is int and row['completedFitScopes'] == len(scopes)
                            and all(value['ended'] for value in scopes.values())
                            and type(row['settledFitBatches']) is int and row['settledFitBatches'] == settled_batches
                            and type(row['settledLeases']) is int
                            and row['settledLeases'] == settled > 0
                            and observed['allocatedBytes'] + policy['controlReserveBytes'] <= policy['maximumAdditionalBytes'], 'ledger complete footer/settlement/quota differs')
                    completed = True
                else:
                    key = row['phase'], row['job'], row['stage']
                    require((key in expected_bounds or row['phase'] == 'fit_batch') and row['schema'] == 'troop_dds_allocated_batch_ledger/1', 'unallocated phase/job/stage')
                    if event == 'admit':
                        require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'stageScopeId', 'batch', 'upperBound', 'observed', 'reservedBytes', 'sequence', 'policySHA256', 'bindings'}
                                and active is None and row['leaseId'] == header['bindings']['ownerNonce'] + ':' + str(sequence)
                                and row['leaseId'] not in leases, 'overlapping/duplicate/foreign lease')
                        batch_phase_context(row, scope, mutable)
                        if mutable:
                            require({name: files.get(name) for name in mutable} == previous_mutable,
                                    'mutable cache changed between admitted subleases')
                        if row['phase'] in ('fit_stage_open', 'fit_batch', 'fit_stage_close'):
                            upper = batch_upper(policy, unit, row['batch'])
                        else:
                            expected = expected_bounds[key]
                            upper = resource_upper(expected['logicalBytes'], expected['fileSlots'], expected['directorySlots'], unit, policy['directoryEntryReserveBytes'])
                        reserved = policy['controlReserveBytes'] + (0 if row['phase'] == 'finalizer' else policy['finalizerReserveBytes'])
                        require(row['upperBound'] == upper and all(type(value) is int for value in row['upperBound'].values())
                                and type(row['reservedBytes']) is int and row['reservedBytes'] == reserved
                                and observed['allocatedBytes'] + upper['allocatedBytes'] + reserved <= policy['maximumAdditionalBytes']
                                and observed['freeBytes'] >= upper['allocatedBytes'] + reserved + policy['reserveBytes'], 'lease undercomputed or quota/free admission impossible')
                        active = dict(row); active['start'] = observed
                        active['maximumObserved'] = {k: observed[k] for k in ('logicalBytes', 'allocatedBytes', 'fileCount', 'directoryCount', 'freeBytes')}
                        leases[row['leaseId']] = {'admit': row, 'settle': None, 'storedTraceSeals': {}}
                    else:
                        require(active is not None and row['leaseId'] == active['leaseId'] and key == (active['phase'], active['job'], active['stage'])
                                and row['stageScopeId'] == active['stageScopeId'] and row['batch'] == active['batch'], 'observation/settle lacks matching active lease')
                        start, upper = active['start'], active['upperBound']
                        for metric, bound_key in (('logicalBytes', 'logicalBytes'), ('allocatedBytes', 'allocatedBytes'), ('fileCount', 'fileSlots'), ('directoryCount', 'directorySlots')):
                            require(observed[metric] - start[metric] <= upper[bound_key], 'settled observed growth exceeds admitted bound')
                            active['maximumObserved'][metric] = max(active['maximumObserved'][metric], observed[metric])
                        active['maximumObserved']['freeBytes'] = min(active['maximumObserved']['freeBytes'], observed['freeBytes'])
                        require(observed['allocatedBytes'] + active['reservedBytes'] <= policy['maximumAdditionalBytes'], 'observed allocated quota exceeded')
                        if event == 'observe':
                            require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'stageScopeId', 'batch', 'observed', 'sequence', 'policySHA256', 'bindings'}, 'observation fields differ')
                        else:
                            require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'stageScopeId', 'batch', 'upperBound', 'observed', 'reservedBytes', 'peak', 'passed', 'sequence', 'policySHA256', 'bindings'}
                                    and (not mutable or row['phase'] in ('fit_stage_open', 'fit_batch'))
                                    and (row['phase'] != 'fit_stage_close' or scope is not None and scope['closed'])
                                    and (row['phase'] != 'fit_stage_open' or scope is not None and scope['opened']
                                         and 'jobs/' + scope['job'] + '/owned-options.sqlite' in files)
                                    and row['passed'] is True and row['upperBound'] == upper
                                    and all(type(value) is int for value in row['upperBound'].values())
                                    and type(row['reservedBytes']) is int and row['reservedBytes'] == active['reservedBytes'], 'settlement admission substituted/unclosed mutable cache')
                            peak = row['peak']
                            require(set(peak) == {'logicalBytes', 'allocatedBytes', 'fileCount', 'directoryCount', 'freeBytes'}
                                    and all(type(value) is int for value in peak.values()), 'peak scalar contract differs')
                            for metric, bound_key in (('logicalBytes', 'logicalBytes'), ('allocatedBytes', 'allocatedBytes'), ('fileCount', 'fileSlots'), ('directoryCount', 'directorySlots')):
                                require(peak[metric] >= active['maximumObserved'][metric] and peak[metric] - start[metric] <= upper[bound_key], 'peak understates sealed observations or exceeds lease')
                            require(policy['reserveBytes'] + active['reservedBytes'] <= peak['freeBytes'] <= active['maximumObserved']['freeBytes']
                                    and peak['allocatedBytes'] + active['reservedBytes'] <= policy['maximumAdditionalBytes'], 'peak free/retained quota violated')
                            if row['phase'] == 'fit_batch':
                                scope['usedRequests'] += row['batch']['recordCount']
                                scope['usedBatches'] += 1
                                settled_batches += 1
                            leases[row['leaseId']]['settle'] = row
                            active = None; settled += 1
            prefix.update(raw); prefix_bytes += len(raw)
    require(not completed and active is None and scope is None and not mutable
            and leases and settled == len(leases) and all(value['settle'] is not None for value in leases.values())
            and all(value['closed'] and value['ended'] for value in scopes.values()),
            'historical prefix has unfinished leases, fit scopes or mutable ownership')
    require(last_row is not None and last_row['event'] == 'settle'
            and (last_row['phase'], last_row['job'], last_row['stage']) == ('checkpoint', None, None)
            and last_row['passed'] is True
            and leases[last_row['leaseId']]['settle'] == last_row,
            'historical prefix must end at an actual settled PASS checkpoint')
    require(prefix_bytes == cutoffBytes and prefix.hexdigest() == cutoffSHA256,
            'historical cutoff is not the exact bound row-aligned prefix')
    require(raw_before == stamp(path), 'whole historical ledger changed before/end')
    return {'header': header, 'leases': leases, 'files': files, 'directories': sorted(directories),
            'settledLeases': settled, 'inventorySHA256': inventory_sha, 'sha256': raw_before[0], 'bytes': raw_before[1],
            'mode': 'allocated_batch_stored_traces', 'scopes': scopes, 'settledFitBatches': settled_batches,
            'historicalWholeRunAccepted': False,
            'cutoff': {'bytes': cutoffBytes, 'sha256': cutoffSHA256,
                       'lastSequence': last_row['sequence'], 'checkpointLeaseId': last_row['leaseId']}}
