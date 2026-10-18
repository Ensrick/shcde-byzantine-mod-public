"""Separate generic-corpus provenance contract; no encode, install or game API.

Consumes actual producer schemas through exact portable copies. Pixel metrics
remain actual producer evidence and the independent complete-corpus gates.
"""
import contextlib
import hashlib
import io
import json
import math
import re
import struct
import sys
import sysconfig
import stat
import zipfile
from pathlib import Path

if 't' not in globals():
    import transaction as t

KIND = 'corpus-native-bc7-repair'
SCHEMA = 'troop_dds_corpus_native_page_proof/1'
RESOURCE_MODE = 'allocated_stage_stored_traces'
RESOURCE_SCHEMA = 'troop_dds_corpus_native_page_proof/2'
BATCH_RESOURCE_SCHEMA = 'troop_dds_corpus_native_page_proof/3'
BATCH_RESOURCE_MODE = 'allocated_batch_stored_traces'
TRACE_MEMBERS = {'input.jsonl', 'output.jsonl', 'receipt.json', 'worker.log'}
_resource_closure_cache = None
_corpus_closure_cache = None
SOURCES = {'corpus_producer.py', 'corpus_engine.py', 'corpus_repair.py', 'block_codec.py',
           'block_select.py', 'quality.py', 'pipeline.py'}
CODEC_ORIGINAL = 'e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f'
EXTERNAL = 'D:/CodexWork/shcde-byzantine-mod/bc7-dds-20261012'
CONFIGS = [[4, r, s] for r in range(4) for s in (0, 1)] + [[5, r, 0] for r in range(4)]
BUDGETS = [{'configurations': [[4, 0, 0], [4, 0, 1], [5, 0, 0]], 'starts': 1, 'iterations': 1},
           {'configurations': [[4, 0, 0], [4, 0, 1], [5, 0, 0]], 'starts': 6, 'iterations': 8},
           {'configurations': CONFIGS, 'starts': 12, 'iterations': 8}]


def require(condition, message):
    if not condition:
        raise RuntimeError('Generic corpus: ' + message)


def admitted_batch_limit(value):
    """A captured caller supplies this capability; no recipe/package selects it."""
    require(type(value) is int and value in (256, 512), 'unreviewed explicit batch limit')
    return value


def evidence_batch_limit(evidence):
    return admitted_batch_limit(getattr(evidence, 'maximum_batch_records', 256))


def lines(path, maximum=64 * 1024 * 1024):
    require(path.stat().st_size <= maximum, 'JSONL size bound exceeded')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate JSONL key')
            result[key] = value
        return result
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            require(0 < len(line) <= 2 * 1024 * 1024, 'missing/oversized JSONL row')
            yield json.loads(line, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(RuntimeError('Nonfinite JSON')))


def stamp(path):
    return t.codec_stamp(path)


def resource_digest(value):
    return hashlib.sha256((json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()).hexdigest()


def resource_upper(logical, files, directories, unit, entry):
    require(all(type(value) is int and 0 <= value <= 1024 ** 4 for value in (logical, files, directories))
            and type(unit) is int and 512 <= unit <= 16 * 1024 ** 2
            and type(entry) is int and unit <= entry <= 16 * 1024 ** 2, 'resource upper integer/range contract differs')
    padding, entries = files * (unit - 1), (files + directories) * entry
    return {'logicalBytes': logical, 'fileSlots': files, 'directorySlots': directories,
            'filePaddingBytes': padding, 'entryReserveBytes': entries, 'allocatedBytes': logical + padding + entries}


def resource_policy(policy, unit):
    require(set(policy) == {'reserveBytes', 'temporaryBytes', 'maximumAdditionalBytes', 'finalizerReserveBytes',
                'directoryEntryReserveBytes', 'cacheMaximumBytes', 'controlReserveBytes'}
            and all(type(value) is int for value in policy.values()), 'exact allocated resource policy differs')
    ranges = {'reserveBytes': (1024 ** 3, 1024 ** 4), 'temporaryBytes': (1, 2 * 1024 ** 3),
              'maximumAdditionalBytes': (1, 1024 ** 4), 'finalizerReserveBytes': (1, 1024 ** 4),
              'directoryEntryReserveBytes': (unit, 16 * 1024 ** 2), 'cacheMaximumBytes': (65536, 2 * 1024 ** 3),
              'controlReserveBytes': (512 * 1024 ** 2, 1024 ** 3)}
    require(all(low <= policy[key] <= high for key, (low, high) in ranges.items()), 'resource quota/reserve/cap range differs')


def resource_ledger(path, recipe, expected_bindings, expected_bounds):
    """Independent delta replay; never rehash unchanged growing payload per row."""
    require(path.stat().st_size <= 256 * 1024 ** 2, 'allocated ledger byte cap exceeded')
    files, directories, inventory_sha = {}, set(), None
    active, leases, settled, header, completed = None, {}, 0, None, False
    mutable = {}
    prefix = hashlib.sha256(); prefix_bytes = 0
    raw_before = stamp(path)
    with path.open('rb') as stream:
        for sequence, raw in enumerate(stream):
            require(0 < len(raw) <= 4 * 1024 ** 2 and raw.endswith(b'\n') and not completed, 'ledger row/footer/size differs')
            row = parse_bytes(raw)
            require(raw == (json.dumps(row, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode(),
                    'ledger serialization/prefix identity differs')
            require(row['sequence'] == sequence and type(row['sequence']) is int, 'ledger sequence missing/duplicate/reordered')
            if sequence == 0:
                require(set(row) == {'event', 'schema', 'policy', 'allocationUnitBytes', 'sequence', 'policySHA256', 'bindings'}
                        and row['event'] == 'header' and row['schema'] == 'troop_dds_allocated_stage_ledger/1', 'ledger initial header differs')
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
                require(event in ('admit', 'observe', 'settle', 'complete', 'mutable_open', 'mutable_close'), 'incomplete/refused/aborted ledger cannot promote')
                if event != 'complete':
                    phase, job, stage = row['phase'], row['job'], row['stage']
                    require(phase in ('shared_tree', 'checkpoint', 'finalizer') and job is None and stage is None
                            or phase in ('job_setup_official', 'page_publish') and isinstance(job, str) and re.fullmatch('[0-9a-f]{64}', job) and stage is None
                            or phase in ('fit', 'frame_gate') and isinstance(job, str) and re.fullmatch('[0-9a-f]{64}', job)
                                and type(stage) is int and 0 <= stage <= (2 if phase == 'fit' else 3),
                            'ledger exact phase/job/integral stage grammar differs')
                if event in ('mutable_open', 'mutable_close'):
                    require(active is not None and active['phase'] == row['phase'] == 'fit'
                            and row['job'] == active['job'] and row['stage'] == active['stage']
                            and row['leaseId'] == active['leaseId'], 'mutable cache lacks matching active fit lease')
                    main = 'jobs/' + active['job'] + '/owned-options.sqlite'
                    expected_mutable = {name: {'schema': 'troop_dds_mutable_stage_file/1', 'leaseId': active['leaseId'],
                        'maximumBytes': header['policy']['cacheMaximumBytes'] + (0 if name == main else 1024 ** 2)}
                        for name in (main, main + '-journal', main + '-wal', main + '-shm')}
                    if event == 'mutable_open':
                        require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'files', 'sequence', 'policySHA256', 'bindings'}
                                and row['schema'] == 'troop_dds_allocated_stage_ledger/1'
                                and not mutable and row['files'] == expected_mutable, 'mutable open names/caps/ownership differ')
                        mutable = expected_mutable
                        prefix.update(raw); prefix_bytes += len(raw)
                        continue
                    require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'files', 'observed', 'sequence', 'policySHA256', 'bindings'}
                            and mutable == expected_mutable and row['files'] == sorted(expected_mutable), 'mutable close ownership differs')
                    mutable = {}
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
                        require(set(descriptor) == {'bytes', 'sha256', 'allocatedBytes', 'mutableStage'}
                                and name in mutable and descriptor['mutableStage'] == mutable[name]
                                and descriptor['bytes'] <= mutable[name]['maximumBytes']
                                and not name.endswith(('-wal', '-shm')), 'mutable file outside leased exact cache/cap or forbidden WAL/SHM')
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
                        require('mutableStage' not in descriptor and isinstance(descriptor['sha256'], str),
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
                    if active['phase'] == 'fit' and event == 'observe':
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
                    require(set(row) == {'schema', 'event', 'passed', 'settledLeases', 'activeLease', 'observed', 'sequence', 'policySHA256', 'bindings'}
                            and row['schema'] == 'troop_dds_allocated_stage_complete/1' and row['passed'] is True
                            and active is None and not mutable and row['activeLease'] is None and type(row['settledLeases']) is int
                            and row['settledLeases'] == settled > 0
                            and observed['allocatedBytes'] + policy['controlReserveBytes'] <= policy['maximumAdditionalBytes'], 'ledger complete footer/settlement/quota differs')
                    completed = True
                else:
                    key = row['phase'], row['job'], row['stage']
                    require(key in expected_bounds and row['schema'] == 'troop_dds_allocated_stage_ledger/1', 'unallocated phase/job/stage')
                    if event == 'admit':
                        require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'upperBound', 'observed', 'reservedBytes', 'sequence', 'policySHA256', 'bindings'}
                                and active is None and row['leaseId'] == header['bindings']['ownerNonce'] + ':' + str(sequence)
                                and row['leaseId'] not in leases, 'overlapping/duplicate/foreign lease')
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
                        require(active is not None and row['leaseId'] == active['leaseId'] and key == (active['phase'], active['job'], active['stage']), 'observation/settle lacks matching active lease')
                        start, upper = active['start'], active['upperBound']
                        for metric, bound_key in (('logicalBytes', 'logicalBytes'), ('allocatedBytes', 'allocatedBytes'), ('fileCount', 'fileSlots'), ('directoryCount', 'directorySlots')):
                            require(observed[metric] - start[metric] <= upper[bound_key], 'settled observed growth exceeds admitted bound')
                            active['maximumObserved'][metric] = max(active['maximumObserved'][metric], observed[metric])
                        active['maximumObserved']['freeBytes'] = min(active['maximumObserved']['freeBytes'], observed['freeBytes'])
                        require(observed['allocatedBytes'] + active['reservedBytes'] <= policy['maximumAdditionalBytes'], 'observed allocated quota exceeded')
                        if event == 'observe':
                            require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'observed', 'sequence', 'policySHA256', 'bindings'}, 'observation fields differ')
                        else:
                            require(set(row) == {'schema', 'event', 'leaseId', 'phase', 'job', 'stage', 'upperBound', 'observed', 'reservedBytes', 'peak', 'passed', 'sequence', 'policySHA256', 'bindings'}
                                    and not mutable and all('mutableStage' not in descriptor for descriptor in files.values())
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
                            leases[row['leaseId']]['settle'] = row
                            active = None; settled += 1
            prefix.update(raw); prefix_bytes += len(raw)
    require(completed and raw_before == stamp(path), 'missing/changed closed ledger footer')
    return {'header': header, 'leases': leases, 'files': files, 'directories': sorted(directories),
            'settledLeases': settled, 'inventorySHA256': inventory_sha, 'sha256': raw_before[0], 'bytes': raw_before[1]}


def parse_bytes(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate captured JSON key')
            result[key] = value
        return result
    return json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(RuntimeError('Nonfinite JSON')))


def byte_lines(raw):
    require(0 < len(raw) <= 64 * 1024 * 1024, 'captured JSONL size bound exceeded')
    for row in raw.splitlines(keepends=True):
        require(0 < len(row) <= 2 * 1024 * 1024, 'captured JSONL row size bound exceeded')
        yield parse_bytes(row)


def stored_trace(evidence, trace, binding):
    """Replay exact closed raw bytes; never extract or follow historical paths."""
    recipe, recipe_digest = evidence._trace_recipe()
    require(recipe.get('schema') in ('troop_dds_corpus_repair_recipe/2', 'troop_dds_corpus_repair_recipe/3')
            and recipe.get('resourceMode') == (BATCH_RESOURCE_MODE if recipe['schema'].endswith('/3') else RESOURCE_MODE), 'stored traces require explicit matching resource mode')
    descriptors = [trace[k] for k in ('input', 'output', 'receipt')]
    storage_rows = [row.get('storage') for row in descriptors]
    storage_keys = {'schema', 'source', 'sha256', 'bytes', 'manifestSHA256', 'member'}
    for kind, row, storage in zip(('input', 'output', 'receipt'), descriptors, storage_rows):
        require(set(row) == {'source', 'sha256', 'bytes', 'storage'} and isinstance(storage, dict)
                and set(storage) == storage_keys and storage['schema'] == 'troop_dds_stored_fit_trace/1'
                and storage['member'] == kind + ('.json' if kind == 'receipt' else '.jsonl'),
                'stored trace descriptor/mixed representation differs')
        t.codec_relative(row['source']); t.codec_relative(storage['source'])
        require(type(row['bytes']) is int and 0 < row['bytes'] <= 64 * 1024 * 1024
                and re.fullmatch('[0-9a-f]{64}', row['sha256'])
                and type(storage['bytes']) is int and 0 < storage['bytes'] <= 65 * 1024 * 1024
                and re.fullmatch('[0-9a-f]{64}', storage['sha256'])
                and re.fullmatch('[0-9a-f]{64}', storage['manifestSHA256']), 'stored trace byte/hash bound differs')
    reference = {k: storage_rows[0][k] for k in storage_keys - {'member'}}
    require(all({k: row[k] for k in storage_keys - {'member'}} == reference for row in storage_rows),
            'stored trace container identity differs across members')
    require(reference['source'].endswith('/traces.zip')
            and reference['bytes'] <= sum(row['bytes'] for row in descriptors) + 8192 + 65536 + 518,
            'stored trace outer raw/manifest/header cap exceeded before hashing')
    _, path = evidence.output(reference['source'], reference['sha256'])
    require(path.stat().st_size == reference['bytes'], 'stored trace archive length differs')
    cache_key = (stamp(path), t.digest(descriptors), recipe_digest, t.digest(binding))
    if evidence.stored_cache is not None and evidence.stored_cache[0] == cache_key:
        return evidence.stored_cache[1]
    raw_archive = path.read_bytes()
    require(len(raw_archive) == reference['bytes'] and hashlib.sha256(raw_archive).hexdigest() == reference['sha256'],
            'captured stored trace archive differs')
    # No ZIP64, comments, appended data or ignored local/central alias records.
    require(len(raw_archive) >= 22 and raw_archive[-22:-18] == b'PK\x05\x06', 'stored trace EOCD/footer absent or appended')
    footer = struct.unpack('<4s4H2IH', raw_archive[-22:])
    require(footer[1:5] == (0, 0, 5, 5) and footer[-1] == 0
            and footer[5] + footer[6] + 22 == len(raw_archive), 'stored trace ZIP footer/expansion layout differs')
    with zipfile.ZipFile(io.BytesIO(raw_archive)) as archive:
        entries = archive.infolist()
        require(len(entries) == 5 and {entry.filename for entry in entries} == TRACE_MEMBERS | {'manifest.json'}
                and len({entry.filename.casefold() for entry in entries}) == 5 and archive.comment == b'',
                'stored trace member set missing/extra/duplicate/traversal')
        for entry in entries:
            require(entry.filename in TRACE_MEMBERS | {'manifest.json'} and not entry.is_dir()
                    and entry.compress_type == zipfile.ZIP_STORED and entry.compress_size == entry.file_size
                    and entry.flag_bits == 0 and entry.extra == b'' and entry.comment == b''
                    and entry.extract_version == 20 and entry.create_version == 20
                    and stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG)
                    and entry.file_size <= (65536 if entry.filename == 'manifest.json' else
                        8192 if entry.filename == 'worker.log' else 1024 ** 2 if entry.filename == 'receipt.json' else 64 * 1024 * 1024),
                    'stored trace method/link/flags/member expansion differs')
        cursor = 0
        for entry in sorted(entries, key=lambda row: row.header_offset):
            require(entry.header_offset == cursor, 'stored trace orphan/gapped local member')
            local = struct.unpack('<4s5H3I2H', raw_archive[cursor:cursor + 30])
            name_length, extra_length = local[-2:]
            require(local[0] == b'PK\x03\x04' and local[1] == 20 and local[2] == entry.flag_bits == 0
                    and local[3] == entry.compress_type == zipfile.ZIP_STORED
                    and local[6:9] == (entry.CRC, entry.compress_size, entry.file_size)
                    and extra_length == 0
                    and raw_archive[cursor + 30:cursor + 30 + name_length] == entry.filename.encode('ascii'),
                    'stored trace local/central descriptor differs')
            cursor += 30 + name_length + entry.compress_size
        require(cursor == footer[6], 'stored trace hidden local bytes or descriptor gap')
        manifest_raw = archive.read('manifest.json')
        require(hashlib.sha256(manifest_raw).hexdigest() == reference['manifestSHA256'], 'stored trace manifest SHA differs')
        manifest = parse_bytes(manifest_raw)
        require(set(manifest) == {'schema', 'complete', 'leaseId', 'sourceCommit', 'recipeSHA256',
                    'sourceBindingsSHA256', 'fitterBindingSHA256', 'ownerNonce', 'members'}
                and manifest['schema'] == 'troop_dds_stored_fit_trace_manifest/1' and manifest['complete'] is True
                and isinstance(manifest['leaseId'], str) and 0 < len(manifest['leaseId']) <= 128
                and re.fullmatch('[0-9a-f]{32}', manifest['ownerNonce'])
                and manifest['leaseId'].startswith(manifest['ownerNonce'] + ':')
                and manifest['sourceCommit'] == recipe['sourceCommit']
                and manifest['recipeSHA256'] == evidence.inputs[evidence.generic['recipe']]['sha256']
                and manifest['sourceBindingsSHA256'] == resource_digest(recipe['sourceBindings'])
                and manifest['fitterBindingSHA256'] == resource_digest(binding)
                and set(manifest['members']) == TRACE_MEMBERS, 'stored trace source/lease/manifest seal differs')
        resource = evidence.resource_cache
        require(resource is not None, 'stored native selection requires verified closed resource ledger')
        lease = resource['leases'].get(manifest['leaseId'])
        require(lease is not None and lease['settle'] is not None
                and manifest['ownerNonce'] == resource['header']['bindings']['ownerNonce']
                and (lease['admit']['phase'], lease['admit']['job']) == ('fit_batch' if resource.get('mode') == BATCH_RESOURCE_MODE else 'fit', evidence.generic['jobPrefix'].split('/')[-1]),
                'stored source/job/settled lease differs before raw parser')
        owned_archive = resource['files'].get(reference['source'])
        coexistence = lease['storedTraceSeals'].get(reference['source'])
        require(owned_archive is not None and 'mutableStage' not in owned_archive
                and {key: owned_archive[key] for key in ('sha256', 'bytes')} == {key: reference[key] for key in ('sha256', 'bytes')}
                and coexistence == {'archive': {key: reference[key] for key in ('sha256', 'bytes')}, 'members': manifest['members']},
                'stored trace uncharged or raw/archive coexistence not sealed by matching fit lease')
        captured = {}
        parents = set()
        for name in TRACE_MEMBERS:
            row = manifest['members'][name]
            require(set(row) == {'source', 'sha256', 'bytes'}, 'stored raw member descriptor differs')
            t.codec_relative(row['source']); parents.add(row['source'].rsplit('/', 1)[0])
            require(row['source'].endswith('/' + name) and type(row['bytes']) is int and row['bytes'] > 0
                    and archive.getinfo(name).file_size == row['bytes']
                    and re.fullmatch('[0-9a-f]{64}', row['sha256']), 'stored raw member original path/size/hash differs')
            data = archive.read(name)  # ZIP checks CRC; no disk extraction.
            require(len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256'],
                    'stored raw bytes/CRC/SHA differ')
            captured[name] = data
        require(parents == {reference['source'].rsplit('/', 1)[0]}, 'stored raw/container original batch parent differs')
        for row, storage in zip(descriptors, storage_rows):
            require(manifest['members'][storage['member']] == {k: row[k] for k in ('source', 'sha256', 'bytes')},
                    'stored trace logical/member substitution')
    request_rows, result_rows = list(byte_lines(captured['input.jsonl'])), list(byte_lines(captured['output.jsonl']))
    require(request_rows and result_rows, 'stored worker trace empty')
    header, requests = request_rows[0], request_rows[1:]
    budget = {key: header[key] for key in ('configurations', 'starts', 'iterations')}
    require(budget in BUDGETS and type(header['records']) is int and header['records'] == len(requests)
            and 1 <= len(requests) <= evidence_batch_limit(evidence) and {row['role'] for row in requests} <= {'colour', 'mask'}
            and len({row['role'] for row in requests}) == 1, 'stored bounded request/budget/role contract differs')
    require(lease['admit']['stage'] == BUDGETS.index(budget), 'stored source stage/budget lease differs')
    if resource.get('mode') == BATCH_RESOURCE_MODE:
        batch_trace_lease(evidence, manifest, reference, header, requests)
    candidate_maximum = (3, 27, 108)[BUDGETS.index(budget)]
    require(len(captured['input.jsonl']) <= 1024 + sum(281 if row['role'] == 'mask' else 231 for row in requests)
            and len(captured['output.jsonl']) <= 1024 + sum((264 if row['role'] == 'mask' else 202) + 452 * candidate_maximum for row in requests)
            and all(len(row['candidates']) <= candidate_maximum for row in result_rows[1:-1]),
            'stored raw protocol expansion exceeds recomputed budget')
    log_rows = list(byte_lines(captured['worker.log']))
    require(len(log_rows) == 1 and isinstance(log_rows[0], dict)
            and set(log_rows[0]) == {'completed', 'candidates', 'fitSeconds', 'outputSHA256'}, 'stored worker log summary differs')
    log = log_rows[0]
    require(type(log['completed']) is int and log['completed'] == len(request_rows) - 1
            and type(log['candidates']) is int and log['candidates'] == sum(len(row['candidates']) for row in result_rows[1:-1])
            and type(log['fitSeconds']) in (int, float) and math.isfinite(log['fitSeconds']) and log['fitSeconds'] >= 0
            and log['outputSHA256'] == descriptors[1]['sha256'], 'stored worker summary count/output identity differs')
    receipt = parse_bytes(captured['receipt.json'])
    if resource.get('mode') == BATCH_RESOURCE_MODE:
        batch_result_contract(request_rows, result_rows, receipt, log, descriptors, binding)
    result = request_rows, result_rows, receipt, manifest
    evidence.stored_cache = cache_key, result
    return result


class Evidence:
    def __init__(self, paths, inputs, package):
        self.paths, self.inputs, self.package = paths, inputs, package
        self.generic = package['generic']
        t.codec_resource_caps(dict(package, namedInputs=inputs), paths)
        self.before = {name: stamp(path) for name, path in paths.items()}
        self.batch_cache = None
        self.stored_cache = None
        self.resource_cache = None
        self._trace_recipe_memo = None
        self.bundle_root = None
        self.maximum_batch_records = 256  # Historical and ordinary default.

    def named(self, name, fingerprint=None, raw=False):
        require(name in self.paths, 'missing portable role ' + str(name))
        row = self.inputs[name]
        if fingerprint is not None:
            require(row.get('ddsSHA256', row['sha256']) == fingerprint if raw else row['sha256'] == fingerprint,
                    'portable input hash differs: ' + name)
        return self.paths[name]

    def role(self, name):
        return self.named(self.generic[name])

    def read(self, name):
        return t.codec_read(self.role(name))

    def _trace_recipe(self):
        # Only stored_trace/check_batch consume this private read-only object.
        # Other read() calls keep their existing fresh-object behavior.
        role = self.generic['recipe']
        path = self.role('recipe')
        closure = t._codec_closure
        if closure is None:
            recipe = t.codec_read(path)
            return recipe, t.digest(recipe)
        descriptor = self.inputs[role]
        length = descriptor.get('bytes', self.before[role][1])
        key = (closure, role, str(path), descriptor['sha256'], length)
        memo = self._trace_recipe_memo
        if memo is not None and memo[:5] == key:
            return memo[5], memo[6]
        t.codec_stamp(path, descriptor['sha256'], length)
        recipe = t.codec_read(path)
        fingerprint = t.digest(recipe)
        self._trace_recipe_memo = (*key, recipe, fingerprint)
        return recipe, fingerprint

    def output(self, relative, fingerprint=None, raw=False, job=False):
        t.codec_relative(relative)
        key = self.generic['jobPrefix'] + '/' + relative if job else relative
        t.codec_relative(key)
        names = self.generic['outputs']
        require(key in names, 'unbound producer output ' + key)
        name = names[key]
        return name, self.named(name, fingerprint, raw)

    def original(self, relative, fingerprint):
        t.codec_relative(relative)
        name = self.generic['contexts'].get(relative)
        row = self.inputs.get(name, {})
        require(row.get('basis') == 'baseline-art' and row.get('source') == relative and row.get('sha256') == fingerprint,
                'captured original context differs')
        return self.named(name)

    def close(self):
        require(self.before == {name: stamp(path) for name, path in self.paths.items()}, 'portable inputs changed before/end')


def alias_rows(proof, item, initial, final, census):
    source_sha = item['oldSHA256']
    require(census['schema'] == 'troop_dds_repair_generalization_metadata_census/1' and census['diagnosticOnly'] is True
            and census['candidateModified'] is False and census['additionalPixelDecoding'] is False
            and census['sourceAndMetadataIdentitiesUnchanged'] is True, 'original census provenance boundary differs')
    original = sorted([r for r in initial['files'] if r['oldSHA256'] == source_sha], key=lambda r: r['target'])
    published = sorted([r for r in final['files'] if r['oldSHA256'] == source_sha], key=lambda r: r['target'])
    require(original and len(original) == len(published), 'original/final alias coverage differs')
    contexts = {a['source']: a for c in census['cohorts'] for a in c['aliases']}
    expected = []
    for before, after in zip(original, published):
        for key in ('source', 'target', 'oldSHA256', 'role', 'logicalWidth', 'logicalHeight', 'width', 'height'):
            require(before[key] == after[key], 'alias original identity/layout/role changed')
        require(before['source'] in contexts and contexts[before['source']]['oldSHA256'] == source_sha,
                'original alias context missing')
        require(after['newSHA256'] == item['newSHA256'] and after['format'] == 'BC7_UNORM', 'alias output identity diverged')
        context = contexts[before['source']]
        require(context['target'] == before['target'] and context['currentDDS_SHA256'] == before['newSHA256'], 'initial context differs')
        require(context['logicalDimensions'] == [before['logicalWidth'], before['logicalHeight']]
                and context['physicalDimensions'] == [before['width'], before['height']], 'context dimensions differ')
        expected.append({'role': before['role'], 'context': context})
    roles = {r['role'] for r in original}
    require(roles <= {'colour', 'mask', 'white-companion'} and not ('mask' in roles and len(roles) != 1), 'mixed/unknown semantic role')
    require(proof['role'] == ('mask' if 'mask' in roles else 'colour') and proof['aliases'] == expected,
            'page proof omitted/reordered/relabeled original aliases')
    require(item['source'] in {r['source'] for r in original}, 'mapped row is outside cohort')
    return original


def context_frames(context, item, evidence):
    frame = context['frameContext']
    path = evidence.original(frame['table'], frame['tableSHA256'])
    require(frame['kind'] in ('atlas', 'standing'), 'unknown original frame context')
    entries, seen = [], set()
    with path.open(encoding='utf-8-sig') as stream:
        if frame['kind'] == 'atlas':
            require(stream.readline().rstrip('\r\n') == 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu', 'original table header differs')
            for line in stream:
                parts = line.rstrip('\r\n').split('\t'); require(len(parts) == 10, 'original atlas columns differ')
                slot, alternate, page, x, y, w, h = map(int, parts[:7])
                pivot = list(map(float, parts[7:])); key = slot, alternate
                require(key not in seen and alternate in (0, 1) and min(slot, alternate, page, x, y) >= 0 and min(w, h) > 0
                        and x + w <= 4096 and y + h <= 4096 and all(map(math.isfinite, pivot)) and pivot[-1] > 0,
                        'original atlas identities/geometry differ')
                seen.add(key)
                if page == frame['page']:
                    entries.append({'slot': slot, 'alternate': alternate, 'page': page, 'x': x, 'y': y, 'width': w, 'height': h})
        else:
            for line in stream:
                if not line.strip() or line.startswith('#'):
                    continue
                parts = line.rstrip('\r\n').split('\t'); require(len(parts) == 8, 'original standing columns differ')
                if parts[0] != frame['bank']:
                    continue
                facing, x, y, w, h = map(int, parts[1:6])
                require(facing not in seen and 0 <= facing < 8 and all(math.isfinite(float(v)) for v in parts[6:]), 'standing facing/pivot differs')
                seen.add(facing); entries.append({'facing': facing, 'x': x, 'y': y, 'width': w, 'height': h})
            require(seen == set(range(8)), 'standing facing coverage omitted')
    require(len(entries) == frame['rowCount'] > 0, 'original frame count differs')
    for row in entries:
        require(min(row['x'], row['y']) >= 0 and min(row['width'], row['height']) > 0
                and row['x'] + row['width'] <= item['logicalWidth'] and row['y'] + row['height'] <= item['logicalHeight'],
                'selected frame exceeds original source page')
    return entries


def check_frames(proof, item, evidence):
    name, path = evidence.output(proof['frameReport']['source'], proof['frameReport']['sha256'], job=True)
    actual = iter(lines(path)); count = 0
    for number, alias in enumerate(proof['aliases']):
        context = alias['context']
        evidence.original(context['source'], context['oldSHA256'])
        if proof['role'] == 'mask':
            evidence.original(context['pairedOriginalColour'], context['pairedOriginalColourSHA256'])
        for entry in context_frames(context, item, evidence):
            row = next(actual, None)
            require(row is not None and row.get('alias') == context['source'] and row.get('contextNumber') == number
                    and row.get('frame') == entry and row.get('passed') is True and row.get('failures') == []
                    and row.get('supplementalFailures') == [], 'actual frame subset/order/identity/gates differ')
            if proof['role'] == 'mask':
                for channel in ('blue', 'alpha'):
                    measured = row['maskVisibleWeighted'][channel]
                    require(0 <= measured['mae'] <= 3 and 0 <= measured['p99'] <= 24, 'mask supplemental threshold failed')
            count += 1
    require(next(actual, None) is None and proof['gates']['frameCount'] == count, 'actual frame extra/count differs')
    gate = proof['gates']
    require(gate['passed'] is True and gate['failures'] == [] and gate['failedFrameCount'] == 0 and gate['physicalHardHoles'] == 0, 'final page gate failed')
    if proof['role'] == 'mask':
        require(gate['maskRawAlphaPassed'] is True and set(gate['rawAlpha']) == {'allPixels', 'nonzeroSourcePixels'}, 'raw mask alpha omitted')
        for metrics in gate['rawAlpha'].values():
            require(0 <= metrics['mae'] <= 2 and 0 <= metrics['p99'] <= 24 and 0 <= metrics['max'] <= 64, 'raw mask alpha failed')
    return count


def check_build(evidence, proof, recipe):
    binding = proof['fitter']; require(binding == recipe['fitter'], 'fitter recipe differs')
    require(binding['kind'] == 'reviewed_managed_fast_fitter' and binding['runtimeVersion'] == '9.0.13', 'unknown fitter/runtime')
    path = evidence.named(evidence.generic['buildReceipt'], binding['buildReceiptSHA256'])
    build = t.codec_read(path)
    require(build['schema'] == 'troop_dds_fast_bc7_build/1' and build['passed'] is True
            and build['sourceBefore'] == build['sourceAfter'] and build['toolchainBefore'] == build['toolchainAfter']
            and build['sourceAndCompilerRuntimeStable'] is True and build['nugetDependencies'] == [], 'actual build closure failed')
    require(build['binary'] == binding['worker'] and build['binarySHA256'] == binding['binarySHA256'], 'worker build identity differs')
    correspondence = evidence.generic['fitterInputs']; expected = {binding['buildReceipt']: {'sha256': binding['buildReceiptSHA256'], 'bytes': path.stat().st_size}}
    for category in ('sourceBefore', 'toolchainBefore', 'artifacts', 'capturedExplicitCompileProject'):
        require(build[category], 'build inventory missing')
        require(not set(expected) & set(build[category]), 'duplicate build inventory path')
        expected.update(build[category])
    require(set(correspondence) == set(expected) and binding['dotnet'] in expected and binding['worker'] in expected, 'fitter input correspondence incomplete')
    for original, row in expected.items():
        name = correspondence[original]
        require(evidence.inputs[name]['bytes'] == row['bytes'], 'fitter input length differs')
        evidence.named(name, row['sha256'])
    filenames = {'Codec.cs', 'Program.cs', 'FastBc7Fitter.csproj', 'global.json', 'build.py', 'controls.py', 'INTERFACE.md', 'README.md'}
    source_paths = {original.replace('\\', '/'): row for original, row in build['sourceBefore'].items()}
    require({Path(original).name for original in source_paths} == filenames
            and all(original.rsplit('/', 1)[0] == build['source'].replace('\\', '/') for original in source_paths),
            'actual fitter eight-file source set differs')
    for original in build['sourceBefore']:
        row = evidence.inputs[correspondence[original]]
        require(row['basis'] == 'source-export' and row['source'] == t.REL + '/conversion/fast_bc7_fitter/' + Path(original).name,
                'compiled fitter source is outside exact release export')
    require(build['compileSourceFiles'] == ['Codec.cs', 'Program.cs'] and build['implicitSourceGlobsEnabled'] is False,
            'actual fitter compile membership differs')
    wrapper = build['executedWrapperSource']; wrapper_source = build['source'].rstrip('/\\') + '/build.py'
    source_row = source_paths[wrapper_source.replace('\\', '/')]
    require(wrapper['path'].replace('\\', '/') == wrapper_source.replace('\\', '/')
            and wrapper['rawBootstrapSHA256'] == wrapper['executedCapturedSHA256'] == source_row['sha256'],
            'actual fitter executed wrapper differs')
    import xml.etree.ElementTree as ET
    project_original = next(p for p in build['sourceBefore'] if Path(p).name == 'FastBc7Fitter.csproj')
    project = ET.fromstring(evidence.named(correspondence[project_original]).read_bytes())
    group = ET.SubElement(project, 'ItemGroup')
    for name in ('Codec.cs', 'Program.cs'):
        ET.SubElement(group, 'Compile', Include=str(Path(build['source']) / name))
    expected_project = ET.tostring(project, encoding='utf-8', xml_declaration=True)
    generated = build['capturedExplicitCompileProject']; require(len(generated) == 1, 'captured explicit project missing/extra')
    generated_path = next(iter(generated))
    require(evidence.named(correspondence[generated_path]).read_bytes() == expected_project, 'actual captured compile project altered')
    command = build['command']
    require(command[0] == binding['dotnet'] and command[1:3] == ['build', generated_path]
            and all(value in command for value in ('-p:ImportDirectoryBuildProps=false', '-p:ImportDirectoryBuildTargets=false',
                '-p:EnableDefaultItems=false', '-p:UseSharedCompilation=false', '-nodeReuse:false', '--disable-build-servers')),
            'actual build command enables uncontrolled imports/items/server')
    return binding


def check_batch(evidence, option, payload, binding):
    trace = option['fitInputTrace']; require(trace['pathBase'] == 'corpus_output', 'unknown fit path base')
    stored = any('storage' in trace[k] for k in ('input', 'output', 'receipt'))
    if stored:
        require(all('storage' in trace[k] for k in ('input', 'output', 'receipt')), 'mixed raw/stored fit trace')
        requests, results, receipt, manifest = stored_trace(evidence, trace, binding)
        require(evidence.resource_cache is not None, 'stored native selection requires verified closed resource ledger')
        lease = evidence.resource_cache['leases'].get(manifest['leaseId'])
        require(lease is not None and lease['settle'] is not None
                and manifest['ownerNonce'] == evidence.resource_cache['header']['bindings']['ownerNonce']
                and (lease['admit']['phase'], lease['admit']['job'], lease['admit']['stage'])
                    == ('fit_batch' if evidence.resource_cache.get('mode') == BATCH_RESOURCE_MODE else 'fit', evidence.generic['jobPrefix'].split('/')[-1], BUDGETS.index(option['budget'])),
                'stored worker source/job/stage/settled lease differs')
        input_sha, output_sha = trace['input']['sha256'], trace['output']['sha256']
        cache_key = ('stored', trace['input']['storage']['sha256'], trace['input']['storage']['manifestSHA256'])
        evidence.batch_cache = (cache_key, requests, results, receipt)
    else:
        resolved = {}
        for kind in ('input', 'output', 'receipt'):
            resolved[kind] = evidence.output(trace[kind]['source'], trace[kind]['sha256'])[1]
        cache_key = tuple(stamp(resolved[k]) for k in ('input', 'output', 'receipt'))
        if evidence.batch_cache is None or evidence.batch_cache[0] != cache_key:
            evidence.batch_cache = (cache_key, list(lines(resolved['input'])), list(lines(resolved['output'])), t.codec_read(resolved['receipt']))
        input_sha, output_sha = t.sha(resolved['input']), t.sha(resolved['output'])
    _, request_rows, result_rows, receipt = evidence.batch_cache
    header, requests = request_rows[0], request_rows[1:]
    require(header['schema'] == 'troop_dds_fast_bc7_fit_batch/1' and header['pixelOrder'] == 'native-bottom-up-x+4*y'
            and header['records'] == len(requests) and 1 <= len(requests) <= evidence_batch_limit(evidence), 'bounded batch input differs')
    budget = {k: header[k] for k in ('configurations', 'starts', 'iterations')}
    require(budget in BUDGETS and budget == option['budget'], 'unreviewed/mixed fit budget')
    require(receipt['schema'] == 'troop_dds_corpus_fit_batch_receipt/1' and receipt['inputSHA256'] == input_sha
            and receipt['outputSHA256'] == output_sha and receipt['binding'] == binding
            and receipt['completePageProof'] is False, 'actual fit batch receipt differs')
    command = receipt['command']
    require(command[:8] == [binding['dotnet'], 'exec', '--fx-version', '9.0.13', '--roll-forward', 'Disable', binding['worker'], 'fit']
            and len(command) == 12 and command[8] == '--input' and command[10] == '--output', 'fitter argv/runtime policy differs')
    relative_root = evidence.generic['outputRelativeRoot']; t.codec_relative(relative_root)
    require(relative_root.startswith('conversion/corpus-repairs/') and len(relative_root.split('/')) >= 3,
            'actual producer output is outside reviewed corpus namespace')
    recipe = evidence._trace_recipe()[0] if stored else evidence.read('recipe')
    output_root = recipe['outputRoot'].replace('\\', '/').rstrip('/') + '/' + relative_root
    require(command[9].replace('\\', '/') == output_root + '/' + trace['input']['source']
            and command[11].replace('\\', '/') == output_root + '/' + trace['output']['source'],
            'actual fit command input/output is unrelated to retained trace')
    first, footer = result_rows[0], result_rows[-1]
    require(len(result_rows) == len(requests) + 2 and first['schema'] == 'troop_dds_fast_bc7_fit_results/1'
            and first['inputSHA256'] == receipt['inputSHA256'] and first['binarySHA256'] == binding['binarySHA256']
            and first['runtimeVersion'] == '9.0.13' and first['jitPolicy'] == '0'
            and first['pixelOrder'] == header['pixelOrder'] and first['records'] == len(requests)
            and all(first[k] == budget[k] for k in budget)
            and footer['schema'] == 'troop_dds_fast_bc7_batch_complete/1' and footer['completed'] == len(requests)
            and footer['inputSHA256'] == receipt['inputSHA256'] and footer['binarySHA256'] == binding['binarySHA256'], 'actual batch header/footer differs')
    require(len({r['id'] for r in requests}) == len(requests), 'duplicate batch request')
    selected = trace['recordId']; members = []
    for request, result in zip(requests, result_rows[1:-1]):
        require(request['id'] == result['id'], 'batch request/result order differs')
        require(request['role'] in ('colour', 'mask') and re.fullmatch('[0-9a-f]{128}', request['rgbaHex'])
                and (request['role'] == 'colour' and 'pairedAlphaHex' not in request
                     or request['role'] == 'mask' and re.fullmatch('[0-9a-f]{32}', request.get('pairedAlphaHex', ''))),
                'actual batch native input layout/role differs')
        if request['id'] == selected:
            require(request['role'] == ('mask' if option['originalAlphaBlockSHA256'] else 'colour'), 'selected original semantic role differs')
            require(result['sourceRGBA_SHA256'] == hashlib.sha256(bytes.fromhex(request['rgbaHex'])).hexdigest()
                    == option['sourceNativePixelSHA256'], 'owned original source request differs')
            alpha = request.get('pairedAlphaHex')
            require(result.get('pairedAlpha_SHA256') == (hashlib.sha256(bytes.fromhex(alpha)).hexdigest() if alpha is not None else None), 'owned paired-alpha request differs')
            require((alpha is None and option['originalAlphaBlockSHA256'] == [])
                    or (alpha is not None and hashlib.sha256(bytes.fromhex(alpha)).hexdigest() in option['originalAlphaBlockSHA256']),
                    'fit used a synthetic or unrelated original alpha context')
            members = result['candidates']
    matches = [c for c in members if c['payloadHex'] == payload.hex()
               and [c['mode'], c['rotation'], c['indexSelector']] == option['configuration']]
    require(option['fitRequestSHA256'] == selected and matches, 'owned block is not an intact returned member')
    for candidate in matches:
        require(re.fullmatch('[0-9a-f]{128}', candidate['decodedNativeRGBAHex']) is not None,
                'returned native decoder bytes missing')
    return bytes.fromhex(matches[0]['decodedNativeRGBAHex'])


def replay_native(evidence, proof, target, item, binding):
    count = item['width'] // 4 * (item['height'] // 4)
    grid_name, grid_path = evidence.output(proof['nativeChoiceGrid']['source'], proof['nativeChoiceGrid']['sha256'], job=True)
    require(grid_path.stat().st_size == count * 4, 'native grid length differs')
    grid = struct.unpack('<' + 'i' * count, grid_path.read_bytes())
    options = proof['selectedOptions']
    require(options and all(0 <= n < len(options) for n in grid), 'native grid has hole/unknown index')
    owner_name, owner_path = evidence.output(proof['ownedSelectedBlocks']['source'], proof['ownedSelectedBlocks']['sha256'], job=True)
    owned = {}
    for row in lines(owner_path, maximum=1024 * 1024 * 1024):
        offset = row['nativeByteOffset']; require(type(offset) is int and offset >= 148 and (offset - 148) % 16 == 0, 'owned native offset invalid')
        n = (offset - 148) // 16; require(n < count and n not in owned, 'duplicate/out-of-bounds owned block')
        option = options[grid[n]]
        require(option['kind'] == 'owned_mode4_5' and all(row[k] == v for k, v in option.items()), 'owned row differs from native grid option')
        payload = bytes.fromhex(row['payloadHex']); require(len(payload) == 16 and hashlib.sha256(payload).hexdigest() == option['payloadSHA256'], 'owned payload differs')
        mode = next((m for m in range(8) if payload[0] & (1 << m)), None)
        config = option['configuration']
        require(config in CONFIGS and mode == config[0] and mode in (4, 5), 'owned mode/config differs')
        require(config[1:] == ([payload[0] >> 5 & 3, payload[0] >> 7] if mode == 4 else [payload[0] >> 6 & 3, 0]),
                'native rotation/selector bits differ')
        check_batch(evidence, option, payload, binding)
        owned[n] = payload
    require(set(owned) == {n for n, c in enumerate(grid) if options[c]['kind'] == 'owned_mode4_5'}, 'owned native coverage omitted/extra')
    pool = proof['officialPool']; require([r['alphaWeight'] for r in pool] == [1, 4, 8, 16, 32, 64], 'official six-source recipe differs')
    official = [o for o in options if o['kind'] == 'official_whole_same_offset']
    initial_options = [o for o in options if o['kind'] == 'bound_initial_official_candidate']
    require(len(options) <= count + 7 and len(official) == 6 and sorted(map(t.digest, official)) == sorted(map(t.digest, pool))
            and len(initial_options) <= 1
            and len([o for o in options if o['kind'] == 'owned_mode4_5']) == len(owned)
            and len({grid[n] for n in owned}) == len(owned), 'native option membership/coverage exceeds actual bounded selection')
    source_streams = {}
    target_binding = t.codec_raw_binding(target, item)
    changed_hash, changed_count = hashlib.sha256(), 0
    with contextlib.ExitStack() as stack:
        final_stream, header = stack.enter_context(t.codec_dds_stream(target, target_binding, item))
        for index, option in enumerate(options):
            if option['kind'] == 'owned_mode4_5':
                continue
            require(option['kind'] in ('official_whole_same_offset', 'bound_initial_official_candidate'), 'unknown native contribution')
            if option['kind'] == 'official_whole_same_offset':
                require(option in pool and option['member'] == 'payload.dds' and option['container'] == 'zip', 'official contribution not in exact pool')
                name, path = evidence.output(option['archive'], option['archive_sha256'], job=True)
                desc = evidence.inputs[name]
                require(desc['storage'] == 'zip' and desc['ddsSHA256'] == option['payload_sha256'] and desc['ddsBytes'] == option['payload_bytes'], 'official archive/member identity differs')
            else:
                name = evidence.generic['initialOptions'].get(option['path'].replace('\\', '/')); require(name is not None, 'initial BC7 option unbound')
                path = evidence.named(name, option['sha256'], raw=True); desc = evidence.inputs[name]
                initial = evidence.read('initialMapping'); recipe = evidence.read('recipe')
                initial_rows = [r for r in initial['files'] if r['source'] == proof['source']['path']]
                require(len(initial_rows) == 1 and initial_rows[0]['format'] == 'BC7_UNORM'
                        and option['sha256'] == initial_rows[0]['newSHA256']
                        and option['path'].replace('\\', '/') == recipe['candidateInput'].rstrip('/') + '/' + initial_rows[0]['target']
                        and option['mappingSHA256'] == evidence.inputs[evidence.generic['initialMapping']]['sha256'],
                        'initial option is not the exact original mapped BC7 page')
            stream, source_header = stack.enter_context(t.codec_dds_stream(path, desc, item))
            require(source_header == header, 'official/initial/final header differs')
            source_streams[index] = stream
        require(proof['base']['sha256'] == pool[0]['payload_sha256'] and proof['base']['archive'] == pool[0]['archive']
                and proof['base']['headerSHA256'] == hashlib.sha256(header).hexdigest(), 'base/header differs')
        base_index = next((i for i, value in enumerate(options) if value == pool[0]), None)
        require(base_index in source_streams, 'exact official base missing')
        for start in range(0, count, 65536):
            length = min(65536, count - start)
            raw = {i: stream.read(length * 16) for i, stream in source_streams.items()}; final = final_stream.read(length * 16)
            for k in range(length):
                n = start + k; option_index = grid[n]; expected = owned[n] if n in owned else raw[option_index][k * 16:k * 16 + 16]
                actual = final[k * 16:k * 16 + 16]; require(expected == actual, 'final block differs from exact native member')
                if actual != raw[base_index][k * 16:k * 16 + 16]:
                    changed_hash.update(struct.pack('<Q', 148 + n * 16)); changed_count += 1
    return {'blocks': count, 'changedBlocks': changed_count, 'derivedChangedNativeOffsetsSHA256': changed_hash.hexdigest()}


def decoder_snapshot(inventory):
    """Hash/stat the current host roots; private provenance paths are not opened."""
    files = inventory['files']; require(files and inventory['inventorySHA256'] == t.digest(files), 'decoder inventory digest differs')
    roles = {r['role']: r['sha256'] for r in files.values()}
    require(len(roles) == len(files), 'duplicate decoder role')
    site = Path(sysconfig.get_path('platlib'))
    roots = {key: site / key for key in ('PIL', 'numpy', 'numpy.libs', 'pillow.libs')}
    actual, identities = {}, {}
    for key, root in roots.items():
        if root.exists():
            root = t.canonical_absolute(root)
            for path in root.rglob('*'):
                if path.is_file() and path.suffix.lower() in ('.py', '.pyc', '.pyd', '.dll'):
                    path = t.canonical_absolute(path); role = key + '/' + path.relative_to(root).as_posix()
                    identities[role] = stamp(path); actual[role] = identities[role][0]
    for path in (Path(sys.executable), Path(sys.base_prefix) / ('python' + str(sys.version_info.major) + str(sys.version_info.minor) + '.dll')):
        if path.is_file():
            path = t.canonical_absolute(path); role = 'python/' + path.name
            identities[role] = stamp(path); actual[role] = identities[role][0]
    require(actual == roles and inventory['bytecodeWritesDisabled'] is True and sys.dont_write_bytecode,
            'actual executing decoder/interpreter tree differs')
    return identities


def host_decoder(inventory):
    before = decoder_snapshot(inventory)
    from PIL import Image
    require(Image.__version__ == inventory['Pillow'], 'actual Pillow version differs')
    return Image, before


def native_pixels(logical, width, height, item, index, channels):
    bw = item['width'] // 4; bx, by = index % bw, index // bw
    padding = item['height'] - height
    data = bytearray()
    for row in range(4):
        top = item['height'] - 1 - (by * 4 + row) - padding
        for col in range(4):
            left = bx * 4 + col
            if 0 <= top < height and left < width:
                start = (top * width + left) * channels; data.extend(logical[start:start + channels])
            else:
                data.extend(bytes(channels))
    return bytes(data)


def paired_original_sources(aliases):
    # The actual producer records the first alias for each identical source SHA.
    # All aliases still contribute their original alpha blocks and frame gates.
    result = {}
    for alias in aliases:
        context = alias['context']
        result.setdefault(context['pairedOriginalColourSHA256'], context['pairedOriginalColour'])
    return result


def original_pixels(evidence, proof, target, item):
    Image, decoder_before = host_decoder(proof['dependencies'])
    def image_bytes(path, alpha=False):
        with Image.open(path) as image:
            require(image.mode == 'RGBA' and image.size == (item['logicalWidth'], item['logicalHeight']), 'original RGBA dimensions changed')
            image.load()
            return image.getchannel('A').tobytes() if alpha else image.tobytes()
    original = evidence.original(proof['source']['path'], proof['source']['sha256'])
    rgba = image_bytes(original); require(hashlib.sha256(rgba).hexdigest() == proof['source']['pixelSHA256'], 'original logical RGBA identity differs')
    physical = proof['physicalEncoderInput']; require(physical['exactOriginalPixelsPlusTransparentPadding'] is True, 'encoder source pixel boundary missing')
    _, physical_path = evidence.output(physical['source'], physical['sha256'], job=True)
    with Image.open(physical_path) as prepared:
        require(prepared.mode == 'RGBA' and prepared.size == (item['width'], item['height']), 'prepared input geometry/mode differs')
        prepared.load(); pad_top = item['height'] - item['logicalHeight']
        for top in range(item['height']):
            source_top = top - pad_top
            expected = bytes(item['width'] * 4) if source_top < 0 else rgba[source_top * item['logicalWidth'] * 4:(source_top + 1) * item['logicalWidth'] * 4] + bytes((item['width'] - item['logicalWidth']) * 4)
            require(prepared.crop((0, top, item['width'], top + 1)).tobytes() == expected, 'prepared input resampled/changed original pixels or padding')
    _, owner_path = evidence.output(proof['ownedSelectedBlocks']['source'], proof['ownedSelectedBlocks']['sha256'], job=True)
    owned_rows = list(lines(owner_path, maximum=1024 * 1024 * 1024))
    with target.open('rb') as stream:
        tiny_header = bytearray(stream.read(148))
    struct.pack_into('<III', tiny_header, 12, 4, 4, 16)
    for row in owned_rows:
        n = (row['nativeByteOffset'] - 148) // 16
        pixels = native_pixels(rgba, item['logicalWidth'], item['logicalHeight'], item, n, 4)
        require(hashlib.sha256(pixels).hexdigest() == row['sourceNativePixelSHA256'], 'owned original native RGBA differs')
        # The same independent Pillow DDS decoder sees each intact 4x4 member.
        # This also checks the worker's retained native decoded bytes, rather
        # than trusting an arbitrary decodedNativeRGBAHex field.
        decoded_native = check_batch(evidence, row, bytes.fromhex(row['payloadHex']), proof['fitter'])
        import io
        with Image.open(io.BytesIO(bytes(tiny_header) + bytes.fromhex(row['payloadHex']))) as tiny:
            tiny.load()
            # Tiny DDS bytes and worker bytes share native block row order.
            # The complete page below is flipped separately into canonical order.
            require(tiny.tobytes() == decoded_native,
                    'intact owned block independent native decode differs')
    del rgba
    aliases = proof['aliases']
    needed = paired_original_sources(aliases) if proof['role'] == 'mask' else {}
    contexts = {r['originalSHA256']: r for r in proof['pairedOriginalAlphaContexts']}
    require(len(contexts) == len(proof['pairedOriginalAlphaContexts']) and set(contexts) == set(needed), 'original paired-alpha context omitted/extra')
    for fingerprint, path in needed.items():
        row = contexts[fingerprint]; require(row['source'] == path, 'paired original path differs')
        alpha = image_bytes(evidence.original(path, fingerprint), alpha=True)
        require(hashlib.sha256(alpha).hexdigest() == row['originalAlphaSHA256'], 'original logical alpha plane differs')
        _, physical = evidence.output(row['cache'], row['physicalAlphaSHA256'], job=True)
        require(physical.stat().st_size == item['width'] * item['height'], 'physical alpha cache dimensions differ')
        with physical.open('rb') as stream:
            for top in range(item['height']):
                actual = stream.read(item['width']); source_top = top - (item['height'] - item['logicalHeight'])
                expected = bytes(item['width']) if source_top < 0 else alpha[source_top * item['logicalWidth']:(source_top + 1) * item['logicalWidth']] + bytes(item['width'] - item['logicalWidth'])
                require(actual == expected, 'physical original alpha/padding differs')
        indexes = [i for i, a in enumerate(aliases) if a['context']['pairedOriginalColourSHA256'] == fingerprint]
        for owned in owned_rows:
            blocks = owned['originalAlphaBlockSHA256']; require(len(blocks) == len(aliases), 'joint original alpha block coverage differs')
            n = (owned['nativeByteOffset'] - 148) // 16
            digest = hashlib.sha256(native_pixels(alpha, item['logicalWidth'], item['logicalHeight'], item, n, 1)).hexdigest()
            require(all(blocks[i] == digest for i in indexes), 'joint original native alpha block differs')
        del alpha
    with Image.open(target) as image:
        require(image.format == 'DDS' and image.mode == 'RGBA' and image.size == (item['width'], item['height']), 'actual complete DDS decoder differs')
        image.load(); decoded = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        require(hashlib.sha256(decoded).hexdigest() == proof['candidate']['decodedPixelSHA256'], 'actual complete DDS pixels differ')
    require(decoder_before == decoder_snapshot(proof['dependencies']), 'executing decoder/interpreter changed before/end')


FRAME_ADAPTIVE_SETTINGS = {
    'version': 'frame_adaptive_v1', 'denominator': 64,
    'numerators': [0, 64, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 65536, 131072, 262144],
    'contributorsPerFailedFrame': 10, 'maximumAdaptiveCandidates': 13,
    'fitBudgetIndex': 0, 'contextScore': 'sum_all_original_alias_contexts',
    'rawAlphaPopulation': 'any_original_rgba_nonzero',
}


def frame_adaptive_recipe(evidence, proof, recipe, source_authority):
    """The captured caller supplies authority; a package cannot select this mode."""
    require(type(source_authority) is dict and set(source_authority) == {
                'origin', 'sourceCommit', 'recipeSHA256', 'sourceBindings', 'sourceExport'}
            and source_authority['origin'] == 'fresh'
            and evidence.package.get('sourceAuthority') == source_authority
            and proof['sourceCommit'] == recipe['sourceCommit'] == source_authority['sourceCommit']
            and proof['sourceBindings'] == recipe['sourceBindings'] == source_authority['sourceBindings']
            and proof['recipeSHA256'] == source_authority['recipeSHA256']
                == evidence.inputs[evidence.generic['recipe']]['sha256']
            and recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3'
            and recipe.get('maskSelectionPolicy') == 'frame_adaptive_v1'
            and resource_digest(recipe.get('maskFrameAdaptivePolicy')) == resource_digest(FRAME_ADAPTIVE_SETTINGS),
            'frame_adaptive_v1 requires explicit current recipe/source authority')
    declared = source_authority['sourceExport']; role = evidence.generic['sourceExport']
    require(type(declared) is dict and set(declared) == {'path', 'sha256', 'bytes'}
            and type(declared['bytes']) is int and declared['bytes'] > 0
            and evidence.inputs[role]['basis'] == 'proof-evidence'
            and evidence.inputs[role]['sha256'] == declared['sha256']
            and evidence.inputs[role]['bytes'] == declared['bytes'], 'current source export receipt identity differs')
    exported = t.codec_read(evidence.named(role, declared['sha256']))
    require(exported.get('schema') == 'troop_dds_committed_source_export/1'
            and exported['sourceCommit'] == source_authority['sourceCommit']
            and all(exported['sourceBindings'].get(t.REL + '/conversion/' + name) == pin
                    for name, pin in source_authority['sourceBindings'].items()),
            'current source export does not bind exact source8')
    engine = evidence.named(evidence.generic['sources']['corpus_engine.py'])
    require(resource_digest(t.literal_assignment(engine, 'FRAME_ADAPTIVE_SETTINGS'))
                == resource_digest(FRAME_ADAPTIVE_SETTINGS), 'actual bound engine policy literal differs')
    return True


def frame_adaptive_stage_skips(page, recipe):
    """Versioned mask metadata only; final real-file/native gates remain required."""
    stages = page['stages']
    require(page.get('role') == 'mask' and page.get('passed') is True
            and page.get('schema') == 'troop_dds_corpus_native_page_proof/3'
            and page.get('DIAGNOSTIC_ONLY') is False and page.get('nativePayloadProof') is True
            and page['gates']['passed'] is True
            and len(stages) in (1, 2)
            and all(type(row['stage']) is int for row in stages)
            and [row['stage'] for row in stages] == list(range(len(stages)))
            and all(row['gates']['passed'] is (index == len(stages) - 1)
                    for index, row in enumerate(stages)), 'frame_adaptive_v1 native mask stage shape differs')
    require(set(stages[-1]) == {'stage', 'gates'}, 'final adaptive stage must be an ordinary real-file gate')
    if len(stages) == 1:
        return set()
    first = stages[0]
    require(type(first['gates'].get('physicalHardHoles')) is int
            and first['gates']['physicalHardHoles'] >= 0,
            'adaptive physical hole count must be an exact nonnegative integer')
    def search(value, passed):
        require(type(value) is dict and value.get('policy') == 'frame_adaptive_v1'
                and value.get('passed') is passed and value.get('nativePageProof') is False
                and type(value.get('weightedGateCalls')) is int and 0 <= value['weightedGateCalls'] <= 13
                and type(value.get('adaptiveGateCalls')) is int and 0 <= value['adaptiveGateCalls'] <= 13,
                'actual versioned adaptive search summary differs')
        fields = {'policy', 'weightedGateCalls', 'adaptiveGateCalls', 'passed', 'nativePageProof', 'stopReason'}
        reason = value.get('stopReason')
        if passed and reason == 'WEIGHTED_WHOLE_GATE_PASS':
            require(set(value) == fields | {'numerator'} and 1 <= value['weightedGateCalls'] <= 13
                    and value['adaptiveGateCalls'] == 0
                    and type(value.get('numerator')) is int
                    and value['numerator'] == FRAME_ADAPTIVE_SETTINGS['numerators'][value['weightedGateCalls'] - 1],
                    'weighted whole-gate success ordinal differs')
        elif passed and reason == 'ADAPTIVE_WHOLE_GATE_PASS':
            require(set(value) == fields | {'candidateIndex', 'blockPolicySHA256'}
                    and value['weightedGateCalls'] == 13 and value['adaptiveGateCalls'] >= 1
                    and type(value.get('candidateIndex')) is int
                    and value['candidateIndex'] == value['adaptiveGateCalls'] - 1
                    and type(value.get('blockPolicySHA256')) is str
                    and re.fullmatch('[0-9a-f]{64}', value['blockPolicySHA256']),
                    'adaptive whole-gate success ordinal/policy differs')
        else:
            require(not passed and set(value) == fields and reason in {
                'PHYSICAL_HOLES_REMAIN', 'NO_TESTED_SAFE_FRAME_PREFIX',
                'RAW_ALPHA_RED_WITH_ALL_FRAMES_PASS', 'NO_BLOCK_POLICY_CHANGE',
                'MAXIMUM_ADAPTIVE_CANDIDATES'}, 'unknown/unsuccessful adaptive search verdict')
            require((reason == 'PHYSICAL_HOLES_REMAIN' and value['weightedGateCalls'] <= 12
                        and value['adaptiveGateCalls'] == 0)
                    or (reason == 'NO_TESTED_SAFE_FRAME_PREFIX' and value['weightedGateCalls'] == 13
                        and value['adaptiveGateCalls'] == 0)
                    or (reason in {'RAW_ALPHA_RED_WITH_ALL_FRAMES_PASS', 'NO_BLOCK_POLICY_CHANGE'}
                        and value['weightedGateCalls'] == 13 and 1 <= value['adaptiveGateCalls'] <= 13)
                    or (reason == 'MAXIMUM_ADAPTIVE_CANDIDATES' and value['weightedGateCalls'] == 13
                        and value['adaptiveGateCalls'] == 13), 'failed official search counters differ')
    if 'fit' not in first:
        require(set(first) == {'stage', 'gates', 'officialAdaptiveSearch'}
                and first['gates']['physicalHardHoles'] == 0,
                'fit omission requires only a zero-hole official search')
        search(first['officialAdaptiveSearch'], True)
        return {0}
    require(set(first) in ({'stage', 'gates', 'fit', 'adaptiveSearch'},
                           {'stage', 'gates', 'officialAdaptiveSearch', 'fit', 'adaptiveSearch'}),
            'fitted adaptive mask stage fields differ')
    require(('officialAdaptiveSearch' in first) is (first['gates']['physicalHardHoles'] == 0),
            'official search presence must match the original zero-hole gate')
    if 'officialAdaptiveSearch' in first:
        require(first['gates']['physicalHardHoles'] == 0, 'official search requires zero physical holes')
        search(first['officialAdaptiveSearch'], False)
    fit = first['fit']
    require(type(fit) is dict and set(fit) == {
                'blocksAttempted', 'selectionImprovements', 'elapsedSeconds', 'completeFrameProof'}
            and type(fit['blocksAttempted']) is int and 1 <= fit['blocksAttempted'] <= recipe['maximumBlocksPerStage']
            and type(fit['selectionImprovements']) is int and fit['selectionImprovements'] == 0
            and type(fit['elapsedSeconds']) in (int, float) and 0 <= fit['elapsedSeconds'] < float('inf')
            and fit['completeFrameProof'] is False,
            'actual FIRST-budget collection result differs; it is not a complete frame proof')
    search(first['adaptiveSearch'], True)
    return set()


def source_closure(evidence, proof, recipe, gates, *, source_authority=None):
    names = evidence.generic['sources']
    batched = recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3'
    allocated = batched or recipe.get('schema') == 'troop_dds_corpus_repair_recipe/2'
    sources = SOURCES | {'corpus_resource.py'} if allocated else SOURCES
    require(set(names) == sources and set(proof['sourceBindings']) == sources and recipe['sourceBindings'] == proof['sourceBindings'], 'exact executed-source closure differs')
    for filename, name in names.items():
        row = evidence.inputs[name]
        require(row['basis'] == 'source-export' and row['source'] == t.REL + '/conversion/' + filename
                and row['sha256'] == proof['sourceBindings'][filename], 'executed producer import differs')
    codec = evidence.named(names['block_codec.py'])
    require(proof['codecIdentity'] == {'rawSHA256': t.sha(codec), 'originalNormalizedLFSHA256': hashlib.sha256(codec.read_bytes().replace(b'\r\n', b'\n')).hexdigest()}
            and proof['codecIdentity']['originalNormalizedLFSHA256'] == CODEC_ORIGINAL, 'raw export/original codec identity differs')
    require(proof['gateSettings'] == gates and proof['gateSettingsSHA256'] == recipe['gateSettingsSHA256'] == t.digest(gates), 'quality gates changed')
    adaptive = (frame_adaptive_recipe(evidence, proof, recipe, source_authority)
                if recipe.get('maskSelectionPolicy') == 'frame_adaptive_v1' else False)
    require(recipe['schema'] == ('troop_dds_corpus_repair_recipe/3' if batched else 'troop_dds_corpus_repair_recipe/2' if allocated else 'troop_dds_corpus_repair_recipe/1')
            and (recipe.get('resourceMode') == proof.get('resourceMode') == (BATCH_RESOURCE_MODE if batched else RESOURCE_MODE) if allocated
                 else 'resourceMode' not in recipe and 'resourceMode' not in proof)
            and proof['schema'] == (BATCH_RESOURCE_SCHEMA if batched else RESOURCE_SCHEMA if allocated else SCHEMA)
            and recipe['sourceCommit'] == proof['sourceCommit']
            and re.fullmatch('[0-9a-f]{40}', proof['sourceCommit']) and proof['sourceCommit'] != '0' * 40
            and recipe['budgets'] == BUDGETS and (recipe['maskSelectionPolicy'] in ('sse', 'tail_then_sse') or adaptive)
            and recipe['maskSecondaryPolicy'] == 'raw_alpha_sse_then_original_alpha_weighted_ba_sse', 'recipe/schema/ranking/budget differs')
    planner = evidence.named(names['corpus_repair.py'])
    census_pin = t.literal_assignment(planner, 'COHORTS_SHA')
    require(evidence.inputs[evidence.generic['cohorts']]['sha256'] == census_pin, 'frozen original cohort census differs')
    correspondence = evidence.generic['recipeInputs']
    require(set(correspondence) == set(recipe['namedInputs']), 'actual recipe inputs incomplete')
    for role, row in recipe['namedInputs'].items():
        t.codec_relative(row['source']); evidence.named(correspondence[role], row['sha256'])
    require(correspondence['mapping'] == evidence.generic['initialMapping'] and correspondence['cohorts'] == evidence.generic['cohorts'],
            'recipe/corpus context role differs')
    baseline = evidence.inputs[correspondence['baselineIndex']]
    require(baseline['basis'] == 'baseline-index' and baseline['source'] == 'index.json'
            and baseline['sha256'] == evidence.package['baselineIndexSHA256'], 'recipe original baseline differs')
    encoder = recipe['encoder']
    require(encoder['backend'] == 'gpu' and encoder['adapterIndex'] == 0 and encoder['gpu'] and encoder['driver'], 'encoder backend/device identity absent')
    pin = t.codec_read(evidence.named(evidence.generic['encoderPin']))
    require(evidence.inputs[evidence.generic['encoderPin']]['basis'] == 'source-export'
            and evidence.inputs[evidence.generic['encoderPin']]['source'] == t.REL + '/conversion/encoder-pin.json',
            'official encoder pin is outside exact release export')
    evidence.named(evidence.generic['encoder'], pin['sha256'])
    for option in proof['officialPool']:
        weight = option['alphaWeight']; timing = option['timing']; settings = timing['settings']
        require(option['encoder'] == encoder and timing['backend'] == 'gpu' and timing['bc7AlphaWeight'] == weight,
                'official pool encoder/weight differs')
        expected = {'format': 'BC7_UNORM', 'mipLevels': 1, 'forceDx10': True, 'vflip': True,
                    'ignoreSrgb': True, 'separateAlpha': False, 'premultiply': False, 'backend': 'gpu',
                    'adapterIndex': 0, 'compressionBackend': 'gpu', 'alphaModeFromEncoder': 1,
                    'headerNormalized': False, 'alphaWeight': weight, 'uniformBcWeights': False, 'singleProc': True}
        require(settings == expected, 'actual generic official settings differ')
    t.check_codec_dependency_inputs(evidence.paths, evidence.inputs, evidence.package,
                                    evidence.package['producerProof'], proof['dependencies'])
    require(recipe['dependencyInventorySHA256'] == proof['dependencies']['inventorySHA256']
            and len({r['path'] for r in recipe['dependencyFiles']}) == len(recipe['dependencyFiles'])
            and {r['path']: r['sha256'] for r in recipe['dependencyFiles']}
                == {path: row['sha256'] for path, row in proof['dependencies']['files'].items()},
            'actual declared producer decoder dependency closure differs')
    before, after = evidence.read('before'), evidence.read('after')
    require(before and before == after, 'full original/runtime bindings before/end differ')
    t.check_codec_binding_inputs(evidence.inputs, evidence.package, evidence.package['producerProof'], before)


def check_page(paths, inputs, package, proof, target, item, gates, initial, final, bundle_root=None, resource=None,
               *, source_authority=None):
    """Complete portable generic page check; all global release gates still apply."""
    batched = proof.get('schema') == BATCH_RESOURCE_SCHEMA
    allocated = batched or proof.get('schema') == RESOURCE_SCHEMA
    require(package['kind'] == KIND and proof.get('schema') == (BATCH_RESOURCE_SCHEMA if batched else RESOURCE_SCHEMA if allocated else SCHEMA)
            and proof.get('producerScope') == 'generic_corpus', 'pilot/generic contract relabeling')
    require(proof.get('passed') is True and proof.get('DIAGNOSTIC_ONLY') is False and proof.get('nativePayloadProof') is True
            and proof.get('sourceInputsBeforeAfterStable') is True and proof.get('liveAcceptance') == 'PENDING', 'actual native page proof incomplete')
    require(proof['source']['sha256'] == item['oldSHA256'] and proof['source']['logicalWidth'] == item['logicalWidth']
            and proof['source']['logicalHeight'] == item['logicalHeight'] and proof['candidate']['sha256'] == item['newSHA256']
            and proof['candidate']['format'] == item['format'] == 'BC7_UNORM'
            and all(proof['candidate'][k] is True for k in ('headerUnchanged', 'allBlocksExactlySelected', 'changedSetExactlyListed')),
            'original layout/final candidate proof differs')
    evidence = Evidence(paths, inputs, package)
    evidence.bundle_root = bundle_root
    require(evidence.generic['jobPrefix'] == 'jobs/' + item['oldSHA256'], 'producer job namespace differs')
    recipe = evidence.read('recipe'); require(inputs[evidence.generic['recipe']]['sha256'] == proof['recipeSHA256'], 'actual recipe binding differs')
    source_closure(evidence, proof, recipe, gates, source_authority=source_authority)
    if allocated:
        resource = resource if resource is not None else resource_package_closure(evidence, recipe, initial, final, proof, source_authority=source_authority)
        evidence.resource_cache = resource
        lease = resource['leases'].get(proof.get('resourceLeaseId'))
        require(lease is not None and lease['settle'] is not None
                and (lease['admit']['phase'], lease['admit']['job'], lease['admit']['stage']) == ('page_publish', item['oldSHA256'], None),
                'native page proof lacks exact settled publication lease')
    census = evidence.read('cohorts'); alias_rows(proof, item, initial, final, census)
    require(proof['source']['path'] == proof['aliases'][0]['context']['source'], 'canonical original source alias differs')
    binding = check_build(evidence, proof, recipe)
    frame_count = check_frames(proof, item, evidence)
    require(proof['baseKind'] == 'official-selected', 'unknown generic native base')
    result = replay_native(evidence, proof, target, item, binding)
    require(proof['candidate']['headerSHA256'] == t.codec_raw_binding(target, item)['headerSHA256'], 'exact candidate header differs')
    original_pixels(evidence, proof, target, item)
    evidence.close()
    return {**result, 'frameVisits': frame_count, 'scope': 'Actual generic source/native bytes/original pixel and frame identity replay; complete global gates and live acceptance remain separate'}


def output_budget(recipe, computed):
    root = recipe['outputRoot'].replace('\\', '/')
    require(root == EXTERNAL, 'unreviewed output root')
    require(recipe['treeMode'] == 'copy', 'filesystem copy/hardlink mode differs')
    policy = recipe['diskPolicy']
    require(computed['schema'] == 'troop_dds_corpus_disk_plan/1'
            and computed['compressionSavingsAssumed'] is False and computed['hardlinkSavingsAssumed'] is False,
            'computed storage plan missing or assumes savings')
    fields = ('officialArchiveCeilingBytes', 'privatePhysicalPngCeilingBytes', 'originalAlphaCacheBytes',
              'finalCandidateTreeBytes', 'retainedRepairedDDSBytes', 'fitCacheCeilingBytes', 'fitProofCeilingBytes',
              'frameReportCeilingBytes', 'ownedSelectedProofCeilingBytes', 'peakTemporaryBytes')
    require(all(type(computed[k]) is int and computed[k] >= 0 for k in fields), 'storage ceiling malformed')
    require(computed['maximumAdditionalBytes'] == sum(computed[k] for k in fields), 'cumulative storage ceiling understated')
    require(type(policy['reserveBytes']) is int and policy['reserveBytes'] >= 1024 ** 3
            and type(policy['temporaryBytes']) is int and computed['peakTemporaryBytes'] <= policy['temporaryBytes'] <= 2 * 1024 ** 3
            and policy['temporaryBytes'] > 0 and type(policy['maximumAdditionalBytes']) is int
            and computed['maximumAdditionalBytes'] <= policy['maximumAdditionalBytes'] <= 1024 ** 4,
            'declared cumulative/temp/reserve budget inadequate')
    require(type(recipe['maximumBlocksPerStage']) is int and 1 <= recipe['maximumBlocksPerStage'] <= 1048576
            and computed['maximumBlocksPerStage'] == recipe['maximumBlocksPerStage']
            and 0 < recipe['stageSeconds'] <= 3600, 'unreviewed resource caps')


def expected_disk_plan(evidence, recipe, initial):
    """Recompute producer's ceilings from frozen original identities, not claims."""
    index = t.codec_read(evidence.named(evidence.generic['recipeInputs']['baselineIndex']))
    records = evidence.read('artInventory')
    require(evidence.inputs[evidence.generic['artInventory']]['sha256'] == index['artInventorySHA256'],
            'original art inventory differs')
    census = evidence.read('cohorts')
    by_sha = {}
    for row in initial['files']:
        by_sha.setdefault(row['oldSHA256'], []).append(row)
    raw = archives = prepared = alpha = repaired = requests = failed_frames = maximum_page = 0
    failed_shas, standing_visits = set(), 0
    for cohort in census['cohorts']:
        fingerprint = cohort['sourcePNG_SHA256']
        require(fingerprint in by_sha and fingerprint not in failed_shas, 'unknown/duplicate original failed cohort')
        failed_shas.add(fingerprint)
        rows = sorted(by_sha[fingerprint], key=lambda r: r['target'])
        aliases = cohort['aliases']
        require(cohort['aliasCount'] == len(aliases) == len(rows)
                and {a['source'] for a in aliases} == {r['source'] for r in rows}, 'disk cohort alias coverage differs')
        item = rows[0]
        role = 'mask' if item['role'] == 'mask' else 'colour'
        lookup = {a['source']: a for a in aliases}
        require({r['role'] for r in rows} <= ({'mask'} if role == 'mask' else {'colour', 'white-companion'}),
                'disk original role differs')
        for row in rows:
            context = lookup[row['source']]
            require(context['oldSHA256'] == row['oldSHA256'] and context['target'] == row['target']
                    and context['currentDDS_SHA256'] == row['newSHA256']
                    and context['logicalDimensions'] == [row['logicalWidth'], row['logicalHeight']]
                    and context['physicalDimensions'] == [row['width'], row['height']], 'disk original context differs')
        width, height = item['width'], item['height']
        require(type(width) is int and type(height) is int and 0 < min(width, height) and max(width, height) <= 4096,
                'disk source dimensions outside bounded scope')
        page = width * height; maximum_page = max(maximum_page, page)
        contexts = len({a['pairedOriginalColourSHA256'] for a in aliases}) if role == 'mask' else 1
        require(contexts > 0, 'disk original alpha contexts omitted')
        raw += 6 * (page + 148); archives += 6 * (page + page // 1000 + 65536)
        prepared += page * 4 + page // 100 + 65536
        alpha += contexts * page if role == 'mask' else 0
        requests += min(recipe['maximumBlocksPerStage'], page // 16) * contexts
        repaired += page + 148
        for context in aliases:
            count = len(context_frames(context, item, evidence))
            failed_frames += count
            if context['frameContext']['kind'] == 'standing':
                standing_visits += count
    converted = {r['source'] for r in initial['files']}
    tree = sum(r['payloadBytes'] + 148 for r in initial['files'])
    for path, entry in records.items():
        t.codec_relative(path)
        require(type(entry['bytes']) is int and entry['bytes'] >= 0, 'original inventory byte length malformed')
        if path not in converted:
            tree += entry['bytes']
    final_visits = standing_visits
    for path, entry in records.items():
        if path.endswith('/frames.tsv'):
            table = evidence.original(path, entry['sha256'])
            with table.open(encoding='utf-8-sig') as stream:
                final_visits += max(0, sum(1 for _ in stream) - 1)
    options = requests * 138
    components = {'officialRawDDSBytes': raw, 'officialArchiveCeilingBytes': archives,
                  'privatePhysicalPngCeilingBytes': prepared, 'originalAlphaCacheBytes': alpha,
                  'finalCandidateTreeBytes': tree, 'retainedRepairedDDSBytes': repaired,
                  'fitCacheCeilingBytes': options * 160 + requests * 3 * 2048 + 64 * 1024 ** 2,
                  'fitProofCeilingBytes': options * 640 + requests * 3 * 1024,
                  'frameReportCeilingBytes': (failed_frames * 5 + final_visits) * 16384,
                  'ownedSelectedProofCeilingBytes': requests * 4096,
                  'peakTemporaryBytes': maximum_page * 12 + 128 * 1024 ** 2}
    return {'schema': 'troop_dds_corpus_disk_plan/1', **components,
            'maximumAdditionalBytes': sum(v for k, v in components.items() if k != 'officialRawDDSBytes'),
            'compressionSavingsAssumed': False, 'hardlinkSavingsAssumed': False,
            'maximumBlocksPerStage': recipe['maximumBlocksPerStage'], 'requestCeilingPerStage': requests}


def resource_phase_bounds(evidence, recipe, initial):
    """Independently derive all permitted stage ceilings from captured scope."""
    records, census = evidence.read('artInventory'), evidence.read('cohorts')
    final_gates = t.literal_assignment(evidence.named(evidence.generic['sources']['corpus_repair.py']), 'FINAL_GATES')
    by_sha = {}
    for row in initial['files']:
        by_sha.setdefault(row['oldSHA256'], []).append(row)
    jobs = {}
    for cohort in census['cohorts']:
        fingerprint = cohort['sourcePNG_SHA256']; rows = sorted(by_sha[fingerprint], key=lambda row: row['target'])
        contexts = {alias['source']: alias for alias in cohort['aliases']}
        roles = sorted({row['role'] for row in rows}); role = 'mask' if 'mask' in roles else 'colour'
        aliases = [{'role': row['role'], 'context': contexts[row['source']]} for row in rows]
        paired = sorted({alias['context']['pairedOriginalColourSHA256'] for alias in aliases if role == 'mask'})
        jobs[fingerprint] = {'source_sha256': fingerprint, 'role': role, 'alias_roles': roles,
            'current_dds_sha256': rows[0]['newSHA256'], 'aliases': aliases, 'paired_original_colour_sha256': paired,
            'joint_original_alpha_contexts_required': len(paired) > 1,
            'original_alpha_equivalence': 'UNMEASURED_REQUIRES_EXACT_PIXEL_PROOF',
            'physical_dimensions': [rows[0]['width'], rows[0]['height']], 'one_shared_output_sha256_required': True,
            'producer_proof_schema': 'troop_dds_owned_block_repair_proof/1' if role == 'mask' else 'troop_dds_colour_repair/1',
            'selection_policy': 'explicit_mask_policy_required' if role == 'mask' else 'hard_eligible_class_preserving_min_black_white_sse',
            'fit_context_policy': 'original contexts individually; union candidates then jointly score', 'final_gates': final_gates}
    frame_visits = sum(alias['context']['frameContext']['rowCount'] for job in jobs.values() for alias in job['aliases'] if alias['context']['frameContext']['kind'] == 'standing')
    for path, descriptor in records.items():
        if path.endswith('/frames.tsv'):
            with evidence.original(path, descriptor['sha256']).open(encoding='utf-8-sig') as stream:
                frame_visits += max(0, sum(1 for _ in stream) - 1)
    paths = {row['target']: row['payloadBytes'] + 148 for row in initial['files']}
    converted = {row['source'] for row in initial['files']}
    paths.update({path: descriptor['bytes'] for path, descriptor in records.items() if path not in converted})
    parents = {'art'}
    for path in paths:
        parents.update('art/' + parent.as_posix() for parent in Path(path).parents if parent != Path('.'))
    event, temporary = 8 * 1024 ** 2, recipe['diskPolicy']['temporaryBytes']
    bounds = {('shared_tree', None, None): {'logicalBytes': event + sum(paths.values()) + temporary,
                                          'fileSlots': len(paths) + 2, 'directorySlots': len(parents)},
              ('checkpoint', None, None): {'logicalBytes': event + len(initial['files']) * 65536 + 65536,
                                         'fileSlots': 1, 'directorySlots': 0},
              ('finalizer', None, None): {'logicalBytes': event + frame_visits * 16384 + len(initial['files']) * 65536 + 128 * 1024 ** 2 + temporary,
                                        'fileSlots': 180, 'directorySlots': 0}}
    for fingerprint, job in jobs.items():
        width, height = job['physical_dimensions']; page = width * height; blocks = page // 16
        contexts = max(1, len(job['paired_original_colour_sha256'])) if job['role'] == 'mask' else 1
        frames = sum(alias['context']['frameContext']['rowCount'] for alias in job['aliases'])
        bounds[('job_setup_official', fingerprint, None)] = {'logicalBytes': event + 6 * (page + 148)
            + 6 * (page + page // 1000 + 65536) + page * 4 + page // 100 + 65536
            + (contexts * page if job['role'] == 'mask' else 0) + 6 * 1024 ** 2 + temporary,
            'fileSlots': contexts + 21, 'directorySlots': 8}
        for stage in range(4):
            bounds[('frame_gate', fingerprint, stage)] = {'logicalBytes': event + frames * 16384 * 2 + 65536, 'fileSlots': 2, 'directorySlots': 0}
        count = min(recipe['maximumBlocksPerStage'], blocks)
        requests, batches = count * contexts, ((count + 255) // 256) * contexts
        for stage, candidates in enumerate((3, 27, 108)):
            raw = requests * ((202 if job['role'] == 'colour' else 264) + 452 * candidates + (231 if job['role'] == 'colour' else 281))
            raw += batches * (1024 + 238 + 1024 ** 2 + 8192)
            bounds[('fit', fingerprint, stage)] = {'logicalBytes': event + 2 * raw + batches * (65536 + 4096 + event)
                + 3 * recipe['diskPolicy']['cacheMaximumBytes'] + 4 * 1024 ** 2 + temporary,
                'fileSlots': batches * 5 + 5, 'directorySlots': batches + 1}
        bounds[('page_publish', fingerprint, None)] = {'logicalBytes': event + page + 148 + page // 4
            + blocks * (16384 + 160 * len(job['aliases'])) * 3 + frames * 16384 + len(json.dumps(job).encode()) * 4
            + 16 * 1024 ** 2 + temporary, 'fileSlots': 6, 'directorySlots': 0}
    return bounds, jobs


def common_resource_key(evidence):
    common = ('recipe', 'initialMapping', 'finalMapping', 'artInventory', 'cohorts', 'diskPlan',
              'corpusReceipt', 'before', 'after', 'supplemental', 'resourceLedger')
    roles = {key: evidence.inputs[evidence.generic[key]] for key in common}
    roles['sources'] = {key: evidence.inputs[name] for key, name in evidence.generic['sources'].items()}
    roles['recipeInputs'] = {key: evidence.inputs[name] for key, name in evidence.generic['recipeInputs'].items()}
    roles['outputs'] = {key: evidence.inputs[name] for key, name in evidence.generic['outputs'].items()}
    # Roles use portable source/basis/SHA/length; actual mapped paths are also
    # bound, since an otherwise equal role cannot switch its backing namespace.
    names = {evidence.generic[key] for key in common} | set(evidence.generic['sources'].values())
    names.update(evidence.generic['recipeInputs'].values()); names.update(evidence.generic['outputs'].values())
    paths = sorted(str(evidence.paths[name]) for name in names)
    return t.digest({'roles': roles, 'paths': paths, 'bundleRoot': str(evidence.bundle_root)})


def resource_output_membership(evidence, resource):
    outputs = evidence.generic['outputs']
    expected = {name for name in resource['files'] if not name.startswith('art/')} | {'CORPUS_RECEIPT.json'}
    require('CORPUS_RECEIPT.json' not in resource['files'] and set(outputs) == expected
            and outputs['CORPUS_RECEIPT.json'] == evidence.generic['corpusReceipt'],
            'resource terminal outputs missing/extra or post-footer receipt substituted')
    for name in outputs:
        t.codec_relative(name)


def resource_package_closure(evidence, recipe, initial, final, proof, *, source_authority=None):
    if recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3':
        return batch_resource_package_closure(evidence, recipe, initial, final, proof, source_authority=source_authority)
    global _resource_closure_cache
    baseline_path = evidence.named(evidence.generic['recipeInputs']['baselineIndex'])
    captured_root = baseline_path.parent.parent
    output_root = recipe['outputRoot'].replace('\\', '/')
    require(recipe.get('schema') == 'troop_dds_corpus_repair_recipe/2' and recipe.get('resourceMode') == RESOURCE_MODE
            and recipe['treeMode'] == 'copy' and (output_root == EXTERNAL or output_root == captured_root.as_posix())
            and captured_root.name == 'bc7-dds-20261012' and captured_root.parent.name == '_work',
            'allocated resource mode/root/shared copy not explicit')
    require(set(evidence.generic['sources']) == SOURCES | {'corpus_resource.py'}
            and set(recipe['sourceBindings']) == SOURCES | {'corpus_resource.py'}, 'resource helper missing from executed-source inventory')
    require(recipe['expectedCounts'] == {'mapped_paths': 983, 'source_sha_groups': 817,
                'failed_source_jobs': 338, 'affected_alias_paths': 407}
            and len(final['files']) == 983 and len(final['metadata']) == 168, 'resource mode cannot shorten corpus/finalizer scope')
    cache_key = common_resource_key(evidence)
    active_closure = getattr(t, '_codec_closure', None)
    if active_closure is not None and _resource_closure_cache is not None and _resource_closure_cache[0] is active_closure:
        require(cache_key == _resource_closure_cache[1], 'common closed resource identities differ across corpus packages')
        evidence.resource_cache = _resource_closure_cache[2]
        return evidence.resource_cache
    computed = evidence.read('diskPlan')
    require(set(computed) == {'schema', 'resourceMode', 'worstCasePlan', 'sharedTreeUpperBound', 'finalizerUpperBound',
                'policy', 'allocationUnitBytes', 'completionWithinQuotaGuaranteed', 'compressionSavingsAssumed', 'hardlinkSavingsAssumed'}
            and computed['schema'] == 'troop_dds_corpus_disk_plan/2' and computed['resourceMode'] == RESOURCE_MODE
            and computed['completionWithinQuotaGuaranteed'] is False and computed['compressionSavingsAssumed'] is False
            and computed['hardlinkSavingsAssumed'] is False and computed['policy'] == recipe['diskPolicy'],
            'allocated plan relabeling/guarantee/savings differs')
    require(computed['worstCasePlan'] == expected_disk_plan(evidence, recipe, initial), 'resource mode discarded/reduced original worstcase scope')
    unit = computed['allocationUnitBytes']; resource_policy(recipe['diskPolicy'], unit)
    require(type(recipe['maximumBlocksPerStage']) is int and 1 <= recipe['maximumBlocksPerStage'] <= 1048576
            and type(recipe['stageSeconds']) in (int, float) and 0 < recipe['stageSeconds'] <= 3600
            and recipe['diskPolicy']['temporaryBytes'] >= computed['worstCasePlan']['peakTemporaryBytes'], 'resource work caps/reserve understate original scope')
    bounds, jobs = resource_phase_bounds(evidence, recipe, initial)
    for phase, field in (('shared_tree', 'sharedTreeUpperBound'), ('finalizer', 'finalizerUpperBound')):
        raw = bounds[(phase, None, None)]
        expected = resource_upper(raw['logicalBytes'], raw['fileSlots'], raw['directorySlots'], unit, recipe['diskPolicy']['directoryEntryReserveBytes'])
        require(computed[field] == expected, 'resource phase plan undercomputed: ' + phase)
    require(recipe['diskPolicy']['finalizerReserveBytes'] >= computed['finalizerUpperBound']['allocatedBytes'], 'complete finalizer reserve inadequate')
    corpus = evidence.read('corpusReceipt'); reference = corpus['resourceLedger']
    require(set(reference) == {'source', 'sha256', 'bytes', 'settledLeases', 'mode'} and reference['source'] == 'RESOURCE_LEDGER.jsonl'
            and reference['mode'] == RESOURCE_MODE and type(reference['settledLeases']) is int, 'closed resource ledger descriptor differs')
    name, ledger_path = evidence.output(reference['source'], reference['sha256'])
    require(evidence.generic.get('resourceLedger') == name and ledger_path.stat().st_size == reference['bytes'], 'portable resource ledger identity differs')
    expected_bindings = {'sourceCommit': recipe['sourceCommit'], 'recipeSHA256': evidence.inputs[evidence.generic['recipe']]['sha256'],
        'sourceBindingsSHA256': resource_digest(recipe['sourceBindings']), 'fitterBindingSHA256': resource_digest(recipe['fitter'])}
    resource = resource_ledger(ledger_path, recipe, expected_bindings, bounds)
    resource_output_membership(evidence, resource)
    require(resource['header']['allocationUnitBytes'] == unit and resource['settledLeases'] == reference['settledLeases'], 'resource closed unit/settled count differs')
    admitted = [lease['admit'] for lease in resource['leases'].values()]
    cursor = 0
    def take(phase, job=None, stage=None):
        nonlocal cursor
        require(cursor < len(admitted) and (admitted[cursor]['phase'], admitted[cursor]['job'], admitted[cursor]['stage']) == (phase, job, stage),
                'resource serial complete corpus phase/job/stage coverage differs')
        row = admitted[cursor]; cursor += 1; return row
    take('shared_tree')
    for job in sorted(jobs.values(), key=lambda row: (row['role'] == 'mask', row['source_sha256'])):
        fingerprint = job['source_sha256']
        final_rows = [row for row in final['files'] if row['oldSHA256'] == fingerprint]
        require(final_rows and all(row.get('corpusRepair') == final_rows[0].get('corpusRepair') for row in final_rows), 'resource job proof reference omitted/diverged')
        declaration = final_rows[0]['corpusRepair']
        _, path = evidence.output(declaration['proof'], declaration['proofSHA256'])
        page = t.codec_read(path)
        require(page.get('schema') == RESOURCE_SCHEMA and page.get('resourceMode') == RESOURCE_MODE
                and page.get('passed') is True and page.get('nativePayloadProof') is True
                and page['source']['sha256'] == fingerprint and page['sourceCommit'] == recipe['sourceCommit']
                and page['recipeSHA256'] == expected_bindings['recipeSHA256'], 'resource job native proof identity/version differs')
        stages = page['stages']
        require(1 <= len(stages) <= 4 and all(type(stage['stage']) is int for stage in stages)
                and [stage['stage'] for stage in stages] == list(range(len(stages)))
                and all(stage['gates']['passed'] is (number == len(stages) - 1) for number, stage in enumerate(stages)),
                'resource original stage/result coverage differs')
        take('job_setup_official', fingerprint)
        for number in range(len(stages)):
            take('frame_gate', fingerprint, number)
            if number < len(stages) - 1:
                take('fit', fingerprint, number)
        publication = take('page_publish', fingerprint)
        require(publication['leaseId'] == page['resourceLeaseId'], 'resource proof publication lease substituted')
        take('checkpoint')
    take('finalizer')
    require(cursor == len(admitted), 'resource ledger extra phase/jobs')
    # Every immutable terminal owned file has a portable byte identity. The
    # ledger itself binds its prior prefix; the final corpus receipt is the
    # documented separately bound control-reserve exception.
    art_records = evidence.read('artInventory')
    expected_art = {row['target']: row['newSHA256'] for row in final['files']}
    expected_metadata = {row['source']: row for row in final['metadata']}
    require(len(expected_metadata) == 168 and all(row['target'] == path for path, row in expected_metadata.items()), 'finalized metadata identities/targets differ')
    registry = t.codec_read(evidence.named(evidence.generic['recipeInputs']['registryAudit']))
    metadata_scope = {row['path']: row['sha256'] for key in ('manifests', 'hashInventories') for row in registry[key]}
    metadata_scope.update({row['path']: row['sha256'] for row in registry['heraldryRegistries'] if Path(row['path']).name != 'standing-frames.tsv'})
    require(len(metadata_scope) == 168 and {key: row['oldSHA256'] for key, row in expected_metadata.items()} == metadata_scope,
            'resource finalizer metadata scope changed')
    converted = {row['source'] for row in final['files']}
    expected_art.update({path: descriptor['sha256'] for path, descriptor in art_records.items() if path not in converted})
    expected_art.update({path: row['newSHA256'] for path, row in expected_metadata.items()})
    converted_targets = {row['target'] for row in final['files']}
    for path, descriptor in resource['files'].items():
        if path == 'RESOURCE_LEDGER.jsonl':
            continue
        require(descriptor['sha256'] is not None and 'mutableStage' not in descriptor, 'terminal mutable file cannot promote')
        if path.startswith('art/'):
            relative = path[4:]
            require(relative in expected_art and descriptor['sha256'] == expected_art[relative], 'terminal shared tree member/hash differs')
            if relative in converted_targets or relative in expected_metadata:
                require(evidence.bundle_root is not None, 'resource tree closure requires actual bundle context')
                actual = t.secure(evidence.bundle_root, relative)
            else:
                actual = evidence.original(relative, descriptor['sha256'])
            require(t.codec_stamp(actual, descriptor['sha256'], descriptor['bytes'])[0] == descriptor['sha256'],
                    'terminal shared tree allocation source bytes/length differ from actual bundle')
        else:
            _, retained = evidence.output(path, descriptor['sha256'])
            require(retained.stat().st_size == descriptor['bytes'], 'terminal retained proof/cache length differs')
    require({path[4:] for path in resource['files'] if path.startswith('art/')} == set(expected_art), 'terminal shared tree incomplete/extra')
    evidence.resource_cache = resource
    if active_closure is not None:
        _resource_closure_cache = active_closure, cache_key, resource
    return resource


def _mask_diagnostic_metric(value, maximum_samples):
    if not isinstance(value, dict) or set(value) != {'samples', 'mae', 'p99', 'max'}:
        raise ValueError('Malformed recorded channel metric')
    samples = value['samples']
    if type(samples) is not int or samples < 0 or samples > maximum_samples:
        raise ValueError('Recorded channel sample count is outside its original rectangle')
    for key in ('mae', 'p99', 'max'):
        number = value[key]
        if type(number) not in (int, float) or not math.isfinite(number) or not 0 <= number <= 255:
            raise ValueError('Invalid recorded channel error')
    if value['p99'] > value['max'] or value['mae'] > value['max']:
        raise ValueError('Recorded percentile/mean exceeds the maximum')
    if samples == 0 and any(value[k] != 0 for k in ('mae', 'p99', 'max')):
        raise ValueError('A zero-sample metric contains errors')
    return value


def _canonical_corpus_supplemental(evidence, final, supplemental, proof):
    """Required physical-stage closure; never a prestage constructor permission."""
    require(evidence.bundle_root is not None and evidence.bundle_root.name == 'bundle' and evidence.bundle_root.is_dir(),
            'Canonical corpus closure requires actual physical stage/bundle')
    with t.canonical_mask_reader(evidence.bundle_root.parent, final) as selected:
        require(selected is not None, 'Complete canonical mask context required')
        module, binding = selected
        require(supplemental['schema'] == 'troop_dds_corpus_supplemental_gate/2' and supplemental['passed'] is True
                and supplemental['failures'] == [] and supplemental['liveAcceptance'] == 'PENDING'
                and supplemental['gateSettingsSHA256'] == proof['gateSettingsSHA256']
                and all(supplemental[k] == binding[k] for k in ('policy', 'policySource', 'shaderProof'))
                and final['encoderEnvironment']['maskPolicy'] == binding
                and supplemental['unreadChannelsDiagnosticOnly'] == ['blue', 'alpha'] and supplemental['rawMaskAlphaDiagnosticOnly'] is True
                and supplemental['thresholds'] == {'visibleWeightedRG': {'mae': 3.0, 'p99': 24}}, 'Current supplemental policy/source/shader/verdict differs')
        masks = {}
        for row in final['files']:
            if row['role'] == 'mask':
                module.require_encoding(row, binding)
                require(row.get('corpusRepair') is None and row.get('codecException') is None, 'Canonical masks cannot inherit legacy repair acceptance')
                masks.setdefault((row['oldSHA256'], row['newSHA256']), []).append(row)
        visits, legacy_ba = 0, 0
        for filename, fingerprint in supplemental['frameReports'].items():
            require(filename in ('frame-quality.jsonl', 'standing-frame-quality.jsonl'), 'unknown final report')
            _, path = evidence.output(filename, fingerprint)
            for row in lines(path, maximum=8 * 1024 ** 3):
                require(row['passed'] is True and row['failures'] == [], 'final original frame gate RED')
                require(row.get('maskPolicySchema') == binding['policy']['schema'] and row.get('maskUnreadChannelsDiagnosticOnly') == ['blue', 'alpha'], 'current frame mask boundary missing')
                area = row['alpha']['samples']; require(type(area) is int and area > 0, 'original frame sample area missing')
                _mask_diagnostic_metric(row['alpha'], area)
                require(type(row.get('maskVisibleWeighted')) is dict and set(row['maskVisibleWeighted']) == {'redTeamTint', 'greenChop', 'blue', 'alpha'}, 'Exact four mask channels required')
                cutoffs = row.get('sevenCutoffAlphaCPU')
                require(type(cutoffs) is dict and set(cutoffs) == {str(value) for value in module.CUTOFFS}, 'Complete seven-cutoff diagnostic domain required')
                require(all(_mask_diagnostic_metric(value, area)['samples'] == area for value in cutoffs.values()), 'Seven-cutoff diagnostics must cover the full frame area')
                channels = {k: _mask_diagnostic_metric(row['maskVisibleWeighted'][k], area) for k in ('redTeamTint', 'greenChop', 'blue', 'alpha')}
                require(len({v['samples'] for v in channels.values()}) == 1, 'mask visible sample coverage differs')
                for k in ('redTeamTint', 'greenChop'):
                    require(channels[k]['mae'] <= 3 and channels[k]['p99'] <= 24, 'current mask R/G gate RED')
                legacy_ba += any(channels[k]['mae'] > 3 or channels[k]['p99'] > 24 for k in ('blue', 'alpha')); visits += 1
        require(set(supplemental['frameReports']) == {'frame-quality.jsonl', 'standing-frame-quality.jsonl'} and visits == supplemental['frameVisits'], 'supplementary frame coverage differs')
        _, raw_path = evidence.output('final-mask-raw-alpha.jsonl', supplemental['maskRawAlphaReportSHA256'])
        observed, legacy_alpha = set(), 0
        for row in lines(raw_path):
            key = row['sourceSHA256'], row['candidateSHA256']
            require(key in masks and key not in observed and row.get('rawAlphaDiagnosticOnly') is True
                    and row['source'] in {r['source'] for r in masks[key]}, 'diagnostic mask omitted/duplicate/foreign')
            observed.add(key); area = masks[key][0]['logicalWidth'] * masks[key][0]['logicalHeight']
            require(set(row['rawAlpha']) == {'allPixels', 'nonzeroSourcePixels'}, 'raw alpha scopes omitted')
            metrics = {scope: _mask_diagnostic_metric(value, area) for scope, value in row['rawAlpha'].items()}
            require(metrics['allPixels']['samples'] == area, 'actual logical mask coverage differs')
            legacy_passed = all(v['max'] <= 64 and v['mae'] <= 2 and v['p99'] <= 24 for v in metrics.values())
            require(row.get('legacyRawAlphaPassed') is legacy_passed and 'passed' not in row, 'legacy raw alpha verdict relabelled')
            legacy_alpha += not legacy_passed
        require(observed == set(masks) and len(observed) == supplemental['uniqueActualMaskDecodes'], 'raw diagnostic mask source/candidate coverage differs')
        require(supplemental['legacyDiagnostics'] == {'blueAlphaFailedFrameVisits': legacy_ba, 'rawAlphaFailedSourceGroups': legacy_alpha}, 'legacy diagnostic counts differ')


def _legacy_corpus_supplemental(evidence, final, supplemental, proof):
    require(supplemental['schema'] == 'troop_dds_corpus_supplemental_gate/1' and supplemental['passed'] is True
            and supplemental['failures'] == [] and supplemental['liveAcceptance'] == 'PENDING'
            and supplemental['gateSettingsSHA256'] == proof['gateSettingsSHA256'], 'supplementary corpus verdict differs')
    visits = 0
    for filename, fingerprint in supplemental['frameReports'].items():
        require(filename in ('frame-quality.jsonl', 'standing-frame-quality.jsonl'), 'unknown final report')
        _, path = evidence.output(filename, fingerprint)
        for row in lines(path, maximum=8 * 1024 ** 3):
            require(row['passed'] is True and row['failures'] == [], 'final original frame gate RED')
            for channel in ('blue', 'alpha'):
                metric = row['maskVisibleWeighted'][channel]
                require(0 <= metric['mae'] <= 3 and 0 <= metric['p99'] <= 24, 'final mask B/A gate RED')
            visits += 1
    require(set(supplemental['frameReports']) == {'frame-quality.jsonl', 'standing-frame-quality.jsonl'}
            and visits == supplemental['frameVisits'], 'supplementary frame coverage differs')
    _, raw_path = evidence.output('final-mask-raw-alpha.jsonl', supplemental['maskRawAlphaReportSHA256'])
    masks = {(r['oldSHA256'], r['newSHA256']) for r in final['files'] if r['role'] == 'mask'}
    observed = set()
    for row in lines(raw_path):
        key = row['sourceSHA256'], row['candidateSHA256']
        require(key in masks and key not in observed and row['passed'] is True, 'raw final mask omitted/duplicate/foreign')
        observed.add(key)
        require(set(row['rawAlpha']) == {'allPixels', 'nonzeroSourcePixels'}, 'raw alpha scopes omitted')
        for metrics in row['rawAlpha'].values():
            require(0 <= metrics['max'] <= 64 and 0 <= metrics['mae'] <= 2 and 0 <= metrics['p99'] <= 24, 'raw final alpha gate RED')
    require(observed == masks and len(observed) == supplemental['uniqueActualMaskDecodes'], 'raw mask source/candidate coverage differs')

def corpus_closure(evidence, initial, final, proof):
    """Bind real receipts, complete aliases and raw-alpha reports, not PASS labels."""
    global _corpus_closure_cache
    recipe = evidence.read('recipe'); corpus = evidence.read('corpusReceipt'); supplemental = evidence.read('supplemental')
    before, after = evidence.read('before'), evidence.read('after')
    batched = recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3'
    allocated = batched or recipe.get('schema') == 'troop_dds_corpus_repair_recipe/2'
    active_closure = getattr(t, '_codec_closure', None)
    common_key = common_resource_key(evidence) if allocated else None
    proof_identity = {key: proof[key] for key in ('sourceCommit', 'recipeSHA256', 'gateSettingsSHA256')}
    if allocated and active_closure is not None and _corpus_closure_cache is not None and _corpus_closure_cache[0] is active_closure:
        require(common_key == _corpus_closure_cache[1] and proof_identity == _corpus_closure_cache[2],
                'whole corpus common roles/source/gates substituted between page groups')
        evidence.resource_cache = _corpus_closure_cache[3]
        return
    require(corpus['schema'] == ('troop_dds_corpus_repair_receipt/3' if batched else 'troop_dds_corpus_repair_receipt/2' if allocated else 'troop_dds_corpus_repair_receipt/1')
            and (corpus.get('resourceMode') == (BATCH_RESOURCE_MODE if batched else RESOURCE_MODE) if allocated else 'resourceMode' not in corpus)
            and corpus['passed'] is True and corpus['liveAcceptance'] == 'PENDING'
            and corpus['sourceCommit'] == proof['sourceCommit'] and corpus['recipeSHA256'] == proof['recipeSHA256']
            and corpus['mappingSHA256'] == evidence.inputs[evidence.generic['finalMapping']]['sha256']
            and corpus['allInputBindingsUnchanged'] is True and before == after and before
            and corpus['inputBindingsBeforeSHA256'] == evidence.inputs[evidence.generic['before']]['sha256']
            and corpus['inputBindingsAfterSHA256'] == evidence.inputs[evidence.generic['after']]['sha256']
            and corpus['supplementalReceiptSHA256'] == evidence.inputs[evidence.generic['supplemental']]['sha256'], 'final corpus closure differs')
    require(final['complete'] is True and final['schema'] == initial['schema'] == 'troop_dds_conversion/1', 'mapping not complete')
    original_rows = {r['source']: r for r in initial['files']}; final_rows = {r['source']: r for r in final['files']}
    require(len(original_rows) == len(initial['files']) and len(final_rows) == len(final['files']) and set(original_rows) == set(final_rows), 'complete mapped source set differs')
    groups = {}
    census = evidence.read('cohorts')
    repaired_sources = {c['sourcePNG_SHA256'] for c in census['cohorts']}
    require(len(repaired_sources) == len(census['cohorts']), 'duplicate original repair cohort')
    for source, row in final_rows.items():
        old = original_rows[source]
        require(all(row[k] == old[k] for k in ('source', 'target', 'oldSHA256', 'role', 'logicalWidth', 'logicalHeight', 'width', 'height')), 'original mapped identity changed')
        prior = groups.setdefault(row['oldSHA256'], row['newSHA256']); require(prior == row['newSHA256'], 'shared-source output identity diverged')
        require((row.get('corpusRepair') is not None) == (row['oldSHA256'] in repaired_sources), 'final producer cohort coverage missing/extra')
        if row['oldSHA256'] not in repaired_sources:
            require(all(row[k] == old[k] for k in ('newSHA256', 'format', 'payloadBytes')), 'unrepaired original candidate was changed')
    require(corpus['sharedSourceIdentityGroups'] == len(groups) and corpus['counts']['mapped_paths'] == len(final_rows)
            and corpus['counts']['source_sha_groups'] == len(groups) and corpus['counts'] == recipe['expectedCounts']
            and corpus['counts']['failed_source_jobs'] == len(repaired_sources)
            and corpus['counts']['affected_alias_paths'] == sum(r['oldSHA256'] in repaired_sources for r in final_rows.values()),
            'complete corpus count differs')
    if any(k in final for k in ('maskPolicy', 'maskPolicySource', 'maskShaderProof')):
        _canonical_corpus_supplemental(evidence, final, supplemental, proof)
    else:
        _legacy_corpus_supplemental(evidence, final, supplemental, proof)
    computed = evidence.read('diskPlan')
    if allocated:
        resource_package_closure(evidence, recipe, initial, final, proof)
        if active_closure is not None:
            _corpus_closure_cache = active_closure, common_key, proof_identity, evidence.resource_cache
    else:
        require(computed == expected_disk_plan(evidence, recipe, initial), 'computed cumulative disk plan differs from original scope')
        output_budget(recipe, computed)


def verify_package(stage, baseline, item, gates, binding):
    """Future exact plan-table hook; no modification of the produced mapping."""
    require(binding['kind'] == KIND, 'unknown aggregate dispatch kind')
    derived = dict(item, codecException=binding)
    package, _ = t.codec_package(stage, derived)
    require(package['kind'] == KIND and package['baselineIndexSHA256'] == t.sha(baseline / 'index.json')
            and package['gateSettings'] == gates and package['gateSettingsSHA256'] == t.digest(gates), 'package original context/gates differ')
    paths = t.codec_inputs(stage, baseline, package); inputs = package['namedInputs']; generic = package['generic']
    proof = t.codec_read(paths[package['producerProof']]); evidence = Evidence(paths, inputs, package)
    evidence.bundle_root = stage / 'bundle'
    initial, final = evidence.read('initialMapping'), evidence.read('finalMapping')
    require(generic['proofRelative'] == generic['jobPrefix'] + '/receipt.json', 'actual proof output path differs')
    rows = [r for r in final['files'] if r['oldSHA256'] == item['oldSHA256']]
    require(rows and all(r.get('corpusRepair') == {'proof': generic['proofRelative'], 'proofSHA256': inputs[package['producerProof']]['sha256'],
                                                 'sourceSHA256': item['oldSHA256']} for r in rows), 'actual final mapping proof reference differs')
    require(package['producerSource'] == generic['sources']['corpus_producer.py'], 'generic producer source dispatch differs')
    target = t.secure(stage / 'bundle', item['target'])
    require(t.sha(target) == item['newSHA256'], 'exact bundled DDS hash differs')
    corpus_closure(evidence, initial, final, proof)
    result = check_page(paths, inputs, package, proof, target, item, gates, initial, final,
                        bundle_root=stage / 'bundle', resource=evidence.resource_cache)
    evidence.close()
    require(t.codec_package(stage, derived)[0] == package and t.codec_inputs(stage, baseline, package) == paths,
            'package declaration changed before/end')
    return result


def aggregate(root, binding, mapping, mapping_sha):
    """Separate release index; the actual final producer mapping stays exact."""
    repaired = {}
    for row in mapping['files']:
        if row.get('corpusRepair') is not None:
            repaired.setdefault(row['oldSHA256'], []).append(row)
    if not repaired:
        require(binding is None, 'unexpected generic release index without repaired rows')
        return {}, set()
    require(binding is not None and binding['source'].startswith('evidence/codec/'), 'generic rows lack explicit release index')
    path = t.codec_ref(root, binding); index = t.codec_read(path)
    require(index['schema'] == 'troop_dds_corpus_native_release_evidence/1'
            and index['mappingSHA256'] == mapping_sha and set(index['groups']) == set(repaired),
            'generic index incomplete/extra/wrong final mapping')
    result, files = {}, {binding['source']}
    for fingerprint, declaration in index['groups'].items():
        require(re.fullmatch('[0-9a-f]{64}', fingerprint) is not None and declaration['kind'] == KIND,
                'unknown generic source group/kind')
        rows = sorted([r for r in mapping['files'] if r['oldSHA256'] == fingerprint], key=lambda r: r['target'])
        require(rows and all(r.get('corpusRepair') is not None and not r.get('codecException') for r in rows),
                'generic alias missing proof or mixes pilot/uniform contract')
        canonical = rows[0]
        package, package_files = t.codec_package(root, dict(canonical, codecException=declaration))
        require(package['namedInputs'][package['generic']['finalMapping']]['sha256'] == mapping_sha,
                'portable final mapping differs from actual unchanged release mapping')
        reference = canonical['corpusRepair']
        require(reference == {'proof': 'jobs/' + fingerprint + '/receipt.json',
                              'proofSHA256': package['namedInputs'][package['producerProof']]['sha256'],
                              'sourceSHA256': fingerprint}
                and all(r['corpusRepair'] == reference for r in rows), 'generic producer proof references diverge')
        result[fingerprint] = {'binding': declaration, 'item': canonical}
        files.update(package_files)
    t.codec_ref(root, binding)
    return result, files


# PRIVATE /3 PROTOTYPE. Original /1 and /2 functions above are retained.

def batch_upper(policy, unit, batch=None):
    """Independent prospective scope/batch allocation, with no saving claim."""
    logical = 8 * 1024 ** 2 + 3 * policy['cacheMaximumBytes'] + 4 * 1024 ** 2 + policy['temporaryBytes']
    files, directories = 5, 1
    if batch is not None:
        logical += 2 * (batch['inputMaximumBytes'] + batch['outputMaximumBytes'] + 1024 ** 2 + 8192) + 65536 + 518
        files, directories = 10, 2
    return resource_upper(logical, files, directories, unit, policy['directoryEntryReserveBytes'])


def batch_declaration(batch, scope, *, maximum_records=256):
    maximum_records = admitted_batch_limit(maximum_records)
    require(type(batch) is dict and set(batch) == {'index', 'recordCount', 'role', 'requestIdsSHA256',
                'inputMaximumBytes', 'outputMaximumBytes'}
            and type(batch['index']) is int and batch['index'] == scope['usedBatches']
            and type(batch['recordCount']) is int and 1 <= batch['recordCount'] <= maximum_records
            and batch['role'] == scope['role'] and re.fullmatch('[0-9a-f]{64}', batch['requestIdsSHA256'])
            and all(type(batch[k]) is int and 1 <= batch[k] <= 64 * 1024 ** 2
                    for k in ('inputMaximumBytes', 'outputMaximumBytes'))
            and scope['usedRequests'] + batch['recordCount'] <= scope['maximumRequests']
            and scope['usedBatches'] < scope['maximumBatches'], 'batch request/index/byte/role/aggregate declaration differs')


def batch_scope_event(row, active, scope, scopes, expected_scopes, header, mutable):
    event = row['event']
    require(active is None and row['schema'] == 'troop_dds_allocated_batch_ledger/1', 'scope transition overlaps active lease')
    if event == 'fit_scope_begin':
        require(set(row) == {'schema', 'event', 'stageScopeId', 'job', 'stage', 'role', 'maximumRequests',
                    'maximumBatches', 'budget', 'sequence', 'policySHA256', 'bindings'}
                and scope is None and not mutable and (row['job'], row['stage']) in expected_scopes
                and type(row['stage']) is int and 0 <= row['stage'] < 3
                and row['stageScopeId'] == header['bindings']['ownerNonce'] + ':' + str(row['sequence'])
                and row['stageScopeId'] not in scopes, 'fit scope identity/job/stage/owner differs')
        expected = expected_scopes[(row['job'], row['stage'])]
        require({key: row[key] for key in ('role', 'maximumRequests', 'maximumBatches', 'budget')} == expected
                and resource_digest(row['budget']) == resource_digest(BUDGETS[row['stage']])
                and all(type(row[key]) is int and row[key] > 0 for key in ('maximumRequests', 'maximumBatches')),
                'fit scope original role/budget/request bounds changed')
        scope = dict(row, usedRequests=0, usedBatches=0, opened=False, closed=False, ended=False)
        scopes[row['stageScopeId']] = scope
        return scope
    require(set(row) == {'schema', 'event', 'stageScopeId', 'job', 'stage', 'usedRequests', 'usedBatches',
                'passed', 'sequence', 'policySHA256', 'bindings'}
            and scope is not None and scope['closed'] and not mutable and row['passed'] is True
            and (row['stageScopeId'], row['job'], row['stage']) == (scope['stageScopeId'], scope['job'], scope['stage'])
            and all(type(row[key]) is int and row[key] == scope[key] for key in ('usedRequests', 'usedBatches')),
            'fit scope ended before immutable cache closure or count differs')
    scope['ended'] = True
    return None


def batch_phase_context(row, scope, mutable, *, maximum_records=256):
    maximum_records = admitted_batch_limit(maximum_records)
    phase = row['phase']
    scoped = phase in ('fit_stage_open', 'fit_batch', 'fit_stage_close')
    if not scoped:
        require(phase in ('shared_tree', 'job_setup_official', 'frame_gate', 'page_publish', 'checkpoint', 'finalizer')
                and scope is None and not mutable and row['stageScopeId'] is None and row['batch'] is None,
                'nonfit phase inside active cache scope or hidden batch')
        return
    require(scope is not None and (row['stageScopeId'], row['job'], row['stage'])
            == (scope['stageScopeId'], scope['job'], scope['stage']), 'sublease stage owner/job/stage substituted')
    if phase == 'fit_stage_open':
        require(not scope['opened'] and not mutable and row['batch'] is None, 'scope open duplicated/out of order')
    elif phase == 'fit_stage_close':
        require(scope['opened'] and not scope['closed'] and mutable and row['batch'] is None, 'scope close outside live cache')
    else:
        require(scope['opened'] and not scope['closed'] and mutable, 'batch lacks live admitted cache scope')
        batch_declaration(row['batch'], scope, maximum_records=maximum_records)


def batch_protocol_identity(header, requests, *, maximum_records=256):
    """Independent exact worker /1 input and budget-aware output grammar caps."""
    maximum_records = admitted_batch_limit(maximum_records)
    budget = {k: header[k] for k in ('configurations', 'starts', 'iterations')}
    require(budget in BUDGETS and set(header) == {'schema', 'pixelOrder', 'records', 'configurations', 'starts', 'iterations'}
            and all(type(budget[k]) is int for k in ('starts', 'iterations'))
            and type(budget['configurations']) is list
            and all(type(row) is list and len(row) == 3 and all(type(x) is int for x in row) for row in budget['configurations'])
            and header['schema'] == 'troop_dds_fast_bc7_fit_batch/1'
            and header['pixelOrder'] == 'native-bottom-up-x+4*y' and type(header['records']) is int
            and header['records'] == len(requests) and 1 <= len(requests) <= maximum_records, 'actual batch header/budget count differs')
    stage = BUDGETS.index(budget)
    input_size = len(json.dumps(header, separators=(',', ':')).encode()) + 1
    output_size = ((698, 699, 773) if maximum_records == 256 else (699, 700, 773))[stage]
    identifiers, roles = [], set()
    for request in requests:
        role, identifier = request['role'], request['id']
        require(role in ('colour', 'mask') and type(identifier) is str and 1 <= len(identifier) <= 240
                and all(33 <= ord(c) <= 126 for c in identifier) and identifier not in identifiers
                and set(request) == ({'id', 'role', 'rgbaHex'} | ({'pairedAlphaHex'} if role == 'mask' else set()))
                and re.fullmatch('[0-9a-f]{128}', request['rgbaHex'])
                and (role != 'mask' or re.fullmatch('[0-9a-f]{32}', request['pairedAlphaHex'])), 'actual ordered request/layout/role differs')
        identifiers.append(identifier); roles.add(role)
        input_size += len(json.dumps(request, separators=(',', ':')).encode()) + 1
        width = 64 if re.fullmatch('[0-9a-f]{64}', identifier) else 6 * len(identifier)
        output_size += (202 if role == 'colour' else 264) - 64 + width + 452 * (3, 27, 108)[stage]
    require(len(roles) == 1 and max(input_size, output_size) <= 64 * 1024 ** 2, 'mixed/overlarge actual batch grammar')
    return {'recordCount': len(requests), 'role': next(iter(roles)), 'requestIdsSHA256': resource_digest(identifiers),
            'inputMaximumBytes': input_size, 'outputMaximumBytes': output_size}, stage


def batch_trace_lease(evidence, manifest, reference, header, requests):
    resource = evidence.resource_cache
    require(resource is not None and resource.get('mode') == 'allocated_batch_stored_traces', 'batch trace lacks new verified ledger')
    lease = resource['leases'].get(manifest['leaseId'])
    require(lease is not None and lease['settle'] is not None and lease['admit']['phase'] == 'fit_batch', 'batch archive lease not settled')
    scope = resource['scopes'].get(lease['admit']['stageScopeId'])
    require(scope is not None and scope['ended'] and scope['closed']
            and (scope['job'], scope['stage']) == (evidence.generic['jobPrefix'].split('/')[-1], lease['admit']['stage']),
            'archive source/job/scope closure differs')
    actual, stage = batch_protocol_identity(header, requests, maximum_records=evidence_batch_limit(evidence))
    require({k: lease['admit']['batch'][k] for k in actual} == actual and stage == scope['stage']
            and scope['budget'] == {k: header[k] for k in ('configurations', 'starts', 'iterations')},
            'actual raw request digest/count/caps/budget differ from admitted batch')
    owned = resource['files'].get(reference['source'])
    seal = lease['storedTraceSeals'].get(reference['source'])
    require(owned is not None and 'mutableStage' not in owned and {k: owned[k] for k in ('sha256', 'bytes')}
            == {k: reference[k] for k in ('sha256', 'bytes')}
            and seal == {'archive': {k: reference[k] for k in ('sha256', 'bytes')}, 'members': manifest['members']},
            'batch trace charged membership/coexistence differs')
    return lease


def batch_candidate_decode(payload):
    """Scalar mode4/5 replay of one retained block; no native codec or image IO."""
    require(type(payload) is bytes and len(payload) == 16, 'retained candidate exact native payload length differs')
    word, offset = int.from_bytes(payload, 'little'), 0
    def get(bits):
        nonlocal offset
        value = (word >> offset) & ((1 << bits) - 1)
        offset += bits
        return value
    mode = 0
    while get(1) == 0:
        mode += 1
        require(mode <= 7, 'retained candidate reserved BC7 mode')
    require(mode in (4, 5), 'retained candidate unsupported BC7 mode')
    rotation = get(2)
    selector = get(1) if mode == 4 else 0
    cb, ab = (5, 6) if mode == 4 else (7, 8)
    vector = [[0] * 3 for _ in range(2)]
    for channel in range(3):
        for endpoint in range(2):
            vector[endpoint][channel] = get(cb)
    scalar = [[get(ab)], [get(ab)]]
    streams = [[get(bits - (i == 0)) for i in range(16)] for bits in (2, 3 if mode == 4 else 2)]
    vb, sb = ((2, 3) if selector == 0 else (3, 2)) if mode == 4 else (2, 2)
    vi, si = streams if selector == 0 else streams[::-1]
    def palette(endpoints, precision, index_bits):
        expanded = [[((v << (8 - precision)) | ((v << (8 - precision)) >> precision))
                     for v in row] for row in endpoints]
        weights = (0, 21, 43, 64) if index_bits == 2 else (0, 9, 18, 27, 37, 46, 55, 64)
        return [[((64 - w) * a + w * b + 32) >> 6 for a, b in zip(*expanded)] for w in weights]
    vp, sp = palette(vector, cb, vb), palette(scalar, ab, sb)
    pixels = []
    for i in range(16):
        pixel = vp[vi[i]] + sp[si[i]]
        if rotation:
            pixel[rotation - 1], pixel[3] = pixel[3], pixel[rotation - 1]
        pixels.extend(pixel)
    require(offset == 128, 'retained candidate BC7 bit count differs')
    return bytes(pixels), [mode, rotation, selector]


def batch_result_contract(request_rows, result_rows, receipt, log, descriptors, binding):
    """Validate all /3 retained records before cache admission, including nonwinners."""
    header, requests = request_rows[0], request_rows[1:]
    budget = {k: header[k] for k in ('configurations', 'starts', 'iterations')}
    maximum = (3, 27, 108)[BUDGETS.index(budget)]
    require(len(result_rows) == len(requests) + 2, 'retained batch result count differs')
    first, footer = result_rows[0], result_rows[-1]
    require(type(first) is dict and set(first) == {'schema', 'inputSHA256', 'binarySHA256', 'runtimeVersion',
                'jitPolicy', 'records', 'pixelOrder', 'configurations', 'starts', 'iterations'}
            and first['schema'] == 'troop_dds_fast_bc7_fit_results/1'
            and first['inputSHA256'] == descriptors[0]['sha256'] and first['binarySHA256'] == binding['binarySHA256']
            and first['runtimeVersion'] == '9.0.13' and first['jitPolicy'] == '0'
            and first['pixelOrder'] == header['pixelOrder'] and type(first['records']) is int
            and first['records'] == len(requests)
            and resource_digest({k: first[k] for k in budget}) == resource_digest(budget),
            'retained batch header/binary/runtime/budget differs')
    require(type(footer) is dict and set(footer) == {'schema', 'inputSHA256', 'binarySHA256',
                'completed', 'candidates', 'fitSeconds', 'batchSeconds'}
            and footer['schema'] == 'troop_dds_fast_bc7_batch_complete/1'
            and footer['inputSHA256'] == descriptors[0]['sha256'] and footer['binarySHA256'] == binding['binarySHA256']
            and type(footer['completed']) is int and footer['completed'] == len(requests) == log['completed']
            and type(footer['candidates']) is int and footer['candidates'] == log['candidates']
            and all(type(footer[k]) in (int, float) and math.isfinite(footer[k]) and footer[k] >= 0
                    for k in ('fitSeconds', 'batchSeconds'))
            and footer['fitSeconds'] == log['fitSeconds'], 'retained footer/log count or finite timings differ')
    require(receipt['inputSHA256'] == descriptors[0]['sha256'] and receipt['outputSHA256'] == descriptors[1]['sha256']
            and type(receipt['elapsedSeconds']) in (int, float) and math.isfinite(receipt['elapsedSeconds'])
            and receipt['elapsedSeconds'] >= 0, 'retained receipt identity or finite elapsed time differs')
    candidate_count = 0
    for request, row in zip(requests, result_rows[1:-1]):
        source = bytes.fromhex(request['rgbaHex'])
        paired = bytes.fromhex(request['pairedAlphaHex']) if request['role'] == 'mask' else None
        require(type(row) is dict and set(row) == {'id', 'sourceRGBA_SHA256', 'pairedAlpha_SHA256', 'candidates'}
                and row['id'] == request['id'] and row['sourceRGBA_SHA256'] == hashlib.sha256(source).hexdigest()
                and row['pairedAlpha_SHA256'] == (hashlib.sha256(paired).hexdigest() if paired is not None else None),
                'retained request/result original source or paired-alpha identity differs')
        require(type(row['candidates']) is list and 1 <= len(row['candidates']) <= maximum,
                'retained request candidate count outside exact budget')
        seen = set()
        for candidate in row['candidates']:
            require(type(candidate) is dict and set(candidate) == {'payloadHex', 'mode', 'rotation', 'indexSelector',
                        'decodedNativeRGBAHex', 'objective', 'fitObjective', 'hardAlpha'}
                    and type(candidate['payloadHex']) is str and re.fullmatch('[0-9a-f]{32}', candidate['payloadHex'])
                    and candidate['payloadHex'] not in seen
                    and type(candidate['decodedNativeRGBAHex']) is str
                    and re.fullmatch('[0-9a-f]{128}', candidate['decodedNativeRGBAHex'])
                    and all(type(candidate[k]) is int for k in ('mode', 'rotation', 'indexSelector'))
                    and [candidate[k] for k in ('mode', 'rotation', 'indexSelector')] in budget['configurations']
                    and all(type(candidate[k]) in (int, float) and math.isfinite(candidate[k]) and candidate[k] >= 0
                            for k in ('objective', 'fitObjective')), 'retained candidate grammar/configuration/finite metrics differ')
            seen.add(candidate['payloadHex'])
            decoded, config = batch_candidate_decode(bytes.fromhex(candidate['payloadHex']))
            require(config == [candidate[k] for k in ('mode', 'rotation', 'indexSelector')]
                    and decoded.hex() == candidate['decodedNativeRGBAHex'], 'retained candidate intact native payload/decoder differs')
            alpha, decoded_alpha = source[3::4], decoded[3::4]
            hard = {'alphaMax': max(abs(a - b) for a, b in zip(alpha, decoded_alpha)),
                'clearPixelsRaisedAbove64': sum(a == 0 and b > 64 for a, b in zip(alpha, decoded_alpha)),
                'opaquePixelsErased': sum(a >= 224 and b < 160 for a, b in zip(alpha, decoded_alpha)),
                'alpha128ClassificationChanges': sum((a >= 128) != (b >= 128) for a, b in zip(alpha, decoded_alpha))}
            hard['passed'] = hard['alphaMax'] <= 64 and not hard['clearPixelsRaisedAbove64'] and not hard['opaquePixelsErased']
            require(resource_digest(candidate['hardAlpha']) == resource_digest(hard), 'retained candidate original hard-alpha metadata differs')
            objective = 0.0
            for i in range(16):
                weights = [alpha[i] / 255.] * 3 + [16.] if paired is None else [(paired[i] / 255.) ** 2] * 2 + [.01, .05]
                objective += sum((decoded[4 * i + c] - source[4 * i + c]) ** 2 * weights[c] for c in range(4))
            require(math.isclose(objective, candidate['objective'], rel_tol=1e-9, abs_tol=1e-6),
                    'retained candidate original weighted objective differs')
        candidate_count += len(row['candidates'])
    require(footer['candidates'] == candidate_count, 'retained footer candidate total differs from all rows')


def batch_resource_ledger(path, recipe, expected_bindings, expected_bounds, expected_scopes):
    """Independent delta replay; never rehash unchanged growing payload per row."""
    require(recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3' and recipe.get('resourceMode') == BATCH_RESOURCE_MODE, 'explicit batch recipe/3 required')
    require(path.stat().st_size <= 256 * 1024 ** 2, 'allocated ledger byte cap exceeded')
    files, directories, inventory_sha = {}, set(), None
    active, leases, settled, header, completed = None, {}, 0, None, False
    mutable, scope, scopes = {}, None, {}
    settled_batches = 0
    prefix = hashlib.sha256(); prefix_bytes = 0
    raw_before = stamp(path)
    with path.open('rb') as stream:
        for sequence, raw in enumerate(stream):
            require(0 < len(raw) <= 4 * 1024 ** 2 and raw.endswith(b'\n') and not completed, 'ledger row/footer/size differs')
            row = parse_bytes(raw)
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
    require(completed and raw_before == stamp(path), 'missing/changed closed ledger footer')
    return {'header': header, 'leases': leases, 'files': files, 'directories': sorted(directories),
            'settledLeases': settled, 'inventorySHA256': inventory_sha, 'sha256': raw_before[0], 'bytes': raw_before[1],
            'mode': 'allocated_batch_stored_traces', 'scopes': scopes, 'settledFitBatches': settled_batches}




def publication_selection_seal(grid, options, job):
    """Exact selected metadata only; never reads/decodes image payload bytes."""
    width, height = job['physical_dimensions']
    blocks = width * height // 16
    require(type(grid) is bytes and len(grid) == blocks * 4,
            'Publication choice-grid byte length differs')
    require(type(options) is list and 1 <= len(options) <= blocks + 7
            and all(type(option) is dict for option in options),
            'Publication bounded selected-options metadata required')
    row_cap = 16384 + 160 * len(job['aliases'])
    kinds = [option.get('kind') for option in options]
    require(kinds.count('official_whole_same_offset') == 6
            and kinds.count('bound_initial_official_candidate') <= 1
            and set(kinds) <= {'official_whole_same_offset', 'bound_initial_official_candidate', 'owned_mode4_5'},
            'Publication selected-option kind membership differs')
    # The unchanged 3x record ceiling covers every owned JSONL row plus
    # all selectedOptions metadata, including official/unselected options.
    # This wrapper gives each option the exact receipt subtree indentation.
    for option in options:
        pretty = json.dumps({'selectedOptions': [option]}, indent=2, allow_nan=False).encode('utf-8')
        require(len(pretty) <= 2 * row_cap,
                'Publication option metadata exceeds preserved record ceiling')
    seen_owned, owned_count = set(), 0
    for (index,) in struct.iter_unpack('<i', grid):
        require(0 <= index < len(options), 'Publication grid has a hole or unknown option')
        if kinds[index] == 'owned_mode4_5':
            require(index not in seen_owned, 'Publication owned option reused across coordinates')
            seen_owned.add(index)
            owned_count += 1
    require(seen_owned == {i for i, kind in enumerate(kinds) if kind == 'owned_mode4_5'},
            'Publication owned option omitted from selected grid')
    option_bytes = json.dumps(options, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    receipt_bytes = json.dumps({'selectedOptions': options}, indent=2, allow_nan=False).encode('utf-8')
    return {'schema': 'troop_dds_publication_selected_metadata/1',
            'physicalBlocks': blocks, 'selectedOptionCount': len(options),
            'ownedSelectedBlockCount': owned_count, 'selectedOptionsReceiptBytes': len(receipt_bytes),
            'nativeChoiceGridSHA256': hashlib.sha256(grid).hexdigest(),
            'selectedOptionsSHA256': hashlib.sha256(option_bytes).hexdigest()}


def batch_phase_bounds(evidence, recipe, initial, final=None):
    # Historical formulas remain exact; sealed new /3 publication uses selected metadata.
    bounds, jobs = resource_phase_bounds(evidence, recipe, initial)
    bounds = {key: value for key, value in bounds.items() if key[0] != 'fit'}
    scopes = {}
    policy = recipe['diskPolicy']
    logical = 8 * 1024 ** 2 + 3 * policy['cacheMaximumBytes'] + 4 * 1024 ** 2 + policy['temporaryBytes']
    for fingerprint, job in jobs.items():
        width, height = job['physical_dimensions']
        blocks = min(recipe['maximumBlocksPerStage'], width * height // 16)
        contexts = max(1, len(job['paired_original_colour_sha256'])) if job['role'] == 'mask' else 1
        for stage in range(3):
            for phase in ('fit_stage_open', 'fit_stage_close'):
                bounds[(phase, fingerprint, stage)] = {'logicalBytes': logical, 'fileSlots': 5, 'directorySlots': 1}
            scopes[(fingerprint, stage)] = {'role': job['role'], 'maximumRequests': blocks * contexts,
                'maximumBatches': ((blocks + 255) // 256) * contexts, 'budget': BUDGETS[stage]}
    if final is not None:
        for fingerprint, job in jobs.items():
            rows = [row for row in final['files'] if row['oldSHA256'] == fingerprint]
            require(rows and all(row.get('corpusRepair') == rows[0].get('corpusRepair') for row in rows),
                    'Publication final proof declaration omitted or differs')
            declaration = rows[0]['corpusRepair']
            _, proof_path = evidence.output(declaration['proof'], declaration['proofSHA256'])
            page_proof = t.codec_read(proof_path)
            if 'publicationSelection' not in page_proof:
                continue  # Historical /3 retains its original generic bound.
            require(page_proof.get('schema') == BATCH_RESOURCE_SCHEMA
                    and page_proof['source']['sha256'] == fingerprint
                    and page_proof['aliases'] == job['aliases'], 'Publication proof job context differs')
            grid_relative = (Path(declaration['proof']).parent / page_proof['nativeChoiceGrid']['source']).as_posix()
            _, grid_path = evidence.output(grid_relative, page_proof['nativeChoiceGrid']['sha256'])
            grid = grid_path.read_bytes()
            seal = publication_selection_seal(grid, page_proof['selectedOptions'], job)
            t.codec_stamp(grid_path, seal['nativeChoiceGridSHA256'], len(grid))
            require(all(type(page_proof['publicationSelection'][key]) is int for key in
                        ('physicalBlocks', 'selectedOptionCount', 'ownedSelectedBlockCount', 'selectedOptionsReceiptBytes'))
                    and page_proof['publicationSelection'] == seal
                    and page_proof['nativeChoiceGrid']['sha256'] == seal['nativeChoiceGridSHA256'],
                    'Publication selection count/content seal differs')
            width, height = job['physical_dimensions']; page = width * height
            frames = sum(alias['context']['frameContext']['rowCount'] for alias in job['aliases'])
            bounds[('page_publish', fingerprint, None)] = {'logicalBytes': 8 * 1024 ** 2 + page + 148 + page // 4
                + seal['ownedSelectedBlockCount'] * (16384 + 160 * len(job['aliases'])) * 3
                + seal['selectedOptionsReceiptBytes'] * 3 + frames * 16384
                + len(json.dumps(job).encode()) * 4 + 16 * 1024 ** 2 + policy['temporaryBytes'],
                'fileSlots': 6, 'directorySlots': 0}
    return bounds, jobs, scopes

def batch_resource_package_closure(evidence, recipe, initial, final, proof, *, source_authority=None):
    global _resource_closure_cache
    adaptive = (frame_adaptive_recipe(evidence, proof, recipe, source_authority)
                if recipe.get('maskSelectionPolicy') == 'frame_adaptive_v1' else False)
    baseline_path = evidence.named(evidence.generic['recipeInputs']['baselineIndex'])
    captured_root = baseline_path.parent.parent
    output_root = recipe['outputRoot'].replace('\\', '/')
    require(recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3' and recipe.get('resourceMode') == BATCH_RESOURCE_MODE
            and recipe['treeMode'] == 'copy' and (output_root == EXTERNAL or output_root == captured_root.as_posix())
            and captured_root.name == 'bc7-dds-20261012' and captured_root.parent.name == '_work',
            'allocated resource mode/root/shared copy not explicit')
    require(set(evidence.generic['sources']) == SOURCES | {'corpus_resource.py'}
            and set(recipe['sourceBindings']) == SOURCES | {'corpus_resource.py'}, 'resource helper missing from executed-source inventory')
    require(recipe['expectedCounts'] == {'mapped_paths': 983, 'source_sha_groups': 817,
                'failed_source_jobs': 338, 'affected_alias_paths': 407}
            and len(final['files']) == 983 and len(final['metadata']) == 168, 'resource mode cannot shorten corpus/finalizer scope')
    cache_key = common_resource_key(evidence)
    active_closure = getattr(t, '_codec_closure', None)
    if active_closure is not None and _resource_closure_cache is not None and _resource_closure_cache[0] is active_closure:
        require(cache_key == _resource_closure_cache[1], 'common closed resource identities differ across corpus packages')
        evidence.resource_cache = _resource_closure_cache[2]
        return evidence.resource_cache
    computed = evidence.read('diskPlan')
    require(set(computed) == {'schema', 'resourceMode', 'worstCasePlan', 'sharedTreeUpperBound', 'finalizerUpperBound',
                'policy', 'allocationUnitBytes', 'completionWithinQuotaGuaranteed', 'compressionSavingsAssumed', 'hardlinkSavingsAssumed'}
            and computed['schema'] == 'troop_dds_corpus_disk_plan/3' and computed['resourceMode'] == BATCH_RESOURCE_MODE
            and computed['completionWithinQuotaGuaranteed'] is False and computed['compressionSavingsAssumed'] is False
            and computed['hardlinkSavingsAssumed'] is False and computed['policy'] == recipe['diskPolicy'],
            'allocated plan relabeling/guarantee/savings differs')
    require(computed['worstCasePlan'] == expected_disk_plan(evidence, recipe, initial), 'resource mode discarded/reduced original worstcase scope')
    unit = computed['allocationUnitBytes']; resource_policy(recipe['diskPolicy'], unit)
    require(type(recipe['maximumBlocksPerStage']) is int and 1 <= recipe['maximumBlocksPerStage'] <= 1048576
            and type(recipe['stageSeconds']) in (int, float) and 0 < recipe['stageSeconds'] <= 3600
            and recipe['diskPolicy']['temporaryBytes'] >= computed['worstCasePlan']['peakTemporaryBytes'], 'resource work caps/reserve understate original scope')
    bounds, jobs, expected_scopes = batch_phase_bounds(evidence, recipe, initial, final)
    for phase, field in (('shared_tree', 'sharedTreeUpperBound'), ('finalizer', 'finalizerUpperBound')):
        raw = bounds[(phase, None, None)]
        expected = resource_upper(raw['logicalBytes'], raw['fileSlots'], raw['directorySlots'], unit, recipe['diskPolicy']['directoryEntryReserveBytes'])
        require(computed[field] == expected, 'resource phase plan undercomputed: ' + phase)
    require(recipe['diskPolicy']['finalizerReserveBytes'] >= computed['finalizerUpperBound']['allocatedBytes'], 'complete finalizer reserve inadequate')
    corpus = evidence.read('corpusReceipt'); reference = corpus['resourceLedger']
    require(set(reference) == {'source', 'sha256', 'bytes', 'settledLeases', 'mode', 'completedFitScopes', 'settledFitBatches'} and reference['source'] == 'RESOURCE_LEDGER.jsonl'
            and reference['mode'] == BATCH_RESOURCE_MODE and type(reference['settledLeases']) is int, 'closed resource ledger descriptor differs')
    name, ledger_path = evidence.output(reference['source'], reference['sha256'])
    require(evidence.generic.get('resourceLedger') == name and ledger_path.stat().st_size == reference['bytes'], 'portable resource ledger identity differs')
    expected_bindings = {'sourceCommit': recipe['sourceCommit'], 'recipeSHA256': evidence.inputs[evidence.generic['recipe']]['sha256'],
        'sourceBindingsSHA256': resource_digest(recipe['sourceBindings']), 'fitterBindingSHA256': resource_digest(recipe['fitter'])}
    resource = batch_resource_ledger(ledger_path, recipe, expected_bindings, bounds, expected_scopes)
    resource_output_membership(evidence, resource)
    require(resource['header']['allocationUnitBytes'] == unit and resource['settledLeases'] == reference['settledLeases'], 'resource closed unit/settled count differs')
    require(type(reference['completedFitScopes']) is int and reference['completedFitScopes'] == len(resource['scopes'])
            and type(reference['settledFitBatches']) is int and reference['settledFitBatches'] == resource['settledFitBatches'],
            'batch closed descriptor counters differ')
    admitted = [lease['admit'] for lease in resource['leases'].values()]
    cursor = 0
    def take(phase, job=None, stage=None):
        nonlocal cursor
        require(cursor < len(admitted) and (admitted[cursor]['phase'], admitted[cursor]['job'], admitted[cursor]['stage']) == (phase, job, stage),
                'resource serial complete corpus phase/job/stage coverage differs')
        row = admitted[cursor]; cursor += 1; return row
    take('shared_tree')
    for job in sorted(jobs.values(), key=lambda row: (row['role'] == 'mask', row['source_sha256'])):
        fingerprint = job['source_sha256']
        final_rows = [row for row in final['files'] if row['oldSHA256'] == fingerprint]
        require(final_rows and all(row.get('corpusRepair') == final_rows[0].get('corpusRepair') for row in final_rows), 'resource job proof reference omitted/diverged')
        declaration = final_rows[0]['corpusRepair']
        _, path = evidence.output(declaration['proof'], declaration['proofSHA256'])
        page = t.codec_read(path)
        require(page.get('schema') == BATCH_RESOURCE_SCHEMA and page.get('resourceMode') == BATCH_RESOURCE_MODE
                and page.get('passed') is True and page.get('nativePayloadProof') is True
                and page['source']['sha256'] == fingerprint and page['sourceCommit'] == recipe['sourceCommit']
                and page['recipeSHA256'] == expected_bindings['recipeSHA256'], 'resource job native proof identity/version differs')
        stages = page['stages']
        require(1 <= len(stages) <= 4 and all(type(stage['stage']) is int for stage in stages)
                and [stage['stage'] for stage in stages] == list(range(len(stages)))
                and all(stage['gates']['passed'] is (number == len(stages) - 1) for number, stage in enumerate(stages)),
                'resource original stage/result coverage differs')
        skipped = set()
        if adaptive:
            require(page['sourceBindings'] == recipe['sourceBindings'] and page['role'] == job['role'],
                    'current adaptive resource proof source/role differs')
            if job['role'] == 'mask':
                skipped = frame_adaptive_stage_skips(page, recipe)
        take('job_setup_official', fingerprint)
        for number in range(len(stages)):
            take('frame_gate', fingerprint, number)
            if number < len(stages) - 1 and number not in skipped:
                opening = take('fit_stage_open', fingerprint, number)
                owner = resource['scopes'].get(opening['stageScopeId'])
                require(owner is not None and owner['ended'] and owner['job'] == fingerprint and owner['stage'] == number,
                        'batch fit scope original job/stage coverage differs')
                index, requests = 0, 0
                while cursor < len(admitted) and admitted[cursor]['phase'] == 'fit_batch':
                    batch = take('fit_batch', fingerprint, number)
                    require(batch['stageScopeId'] == owner['stageScopeId'] and batch['batch']['index'] == index,
                            'batch sequence/source scope differs')
                    requests += batch['batch']['recordCount']; index += 1
                closing = take('fit_stage_close', fingerprint, number)
                require(closing['stageScopeId'] == owner['stageScopeId'] and (requests, index)
                        == (owner['usedRequests'], owner['usedBatches']), 'fit scope aggregate/close differs')
        publication = take('page_publish', fingerprint)
        require(publication['leaseId'] == page['resourceLeaseId'], 'resource proof publication lease substituted')
        take('checkpoint')
    take('finalizer')
    require(cursor == len(admitted), 'resource ledger extra phase/jobs')
    verify_all_batch_traces(evidence, recipe, resource)
    # Every immutable terminal owned file has a portable byte identity. The
    # ledger itself binds its prior prefix; the final corpus receipt is the
    # documented separately bound control-reserve exception.
    art_records = evidence.read('artInventory')
    expected_art = {row['target']: row['newSHA256'] for row in final['files']}
    expected_metadata = {row['source']: row for row in final['metadata']}
    require(len(expected_metadata) == 168 and all(row['target'] == path for path, row in expected_metadata.items()), 'finalized metadata identities/targets differ')
    registry = t.codec_read(evidence.named(evidence.generic['recipeInputs']['registryAudit']))
    metadata_scope = {row['path']: row['sha256'] for key in ('manifests', 'hashInventories') for row in registry[key]}
    metadata_scope.update({row['path']: row['sha256'] for row in registry['heraldryRegistries'] if Path(row['path']).name != 'standing-frames.tsv'})
    require(len(metadata_scope) == 168 and {key: row['oldSHA256'] for key, row in expected_metadata.items()} == metadata_scope,
            'resource finalizer metadata scope changed')
    converted = {row['source'] for row in final['files']}
    expected_art.update({path: descriptor['sha256'] for path, descriptor in art_records.items() if path not in converted})
    expected_art.update({path: row['newSHA256'] for path, row in expected_metadata.items()})
    converted_targets = {row['target'] for row in final['files']}
    for path, descriptor in resource['files'].items():
        if path == 'RESOURCE_LEDGER.jsonl':
            continue
        require(descriptor['sha256'] is not None and 'mutableStage' not in descriptor, 'terminal mutable file cannot promote')
        if path.startswith('art/'):
            relative = path[4:]
            require(relative in expected_art and descriptor['sha256'] == expected_art[relative], 'terminal shared tree member/hash differs')
            if relative in converted_targets or relative in expected_metadata:
                require(evidence.bundle_root is not None, 'resource tree closure requires actual bundle context')
                actual = t.secure(evidence.bundle_root, relative)
            else:
                actual = evidence.original(relative, descriptor['sha256'])
            require(t.codec_stamp(actual, descriptor['sha256'], descriptor['bytes'])[0] == descriptor['sha256'],
                    'terminal shared tree allocation source bytes/length differ from actual bundle')
        else:
            _, retained = evidence.output(path, descriptor['sha256'])
            require(retained.stat().st_size == descriptor['bytes'], 'terminal retained proof/cache length differs')
    require({path[4:] for path in resource['files'] if path.startswith('art/')} == set(expected_art), 'terminal shared tree incomplete/extra')
    evidence.resource_cache = resource
    if active_closure is not None:
        _resource_closure_cache = active_closure, cache_key, resource
    return resource



def verify_all_batch_traces(evidence, recipe, resource):
    # Validate every retained batch's actual raw header/IDs/caps/footer once in
    # the common closure, including batches that supplied no final winner.
    evidence.resource_cache = resource
    for lease in resource['leases'].values():
        if lease['admit']['phase'] != 'fit_batch':
            continue
        require(len(lease['storedTraceSeals']) == 1, 'one admitted worker batch must retain exactly one sealed archive')
        relative, seal = next(iter(lease['storedTraceSeals'].items()))
        name, archive = evidence.output(relative, seal['archive']['sha256'])
        require(archive.stat().st_size == seal['archive']['bytes'], 'retained batch length differs')
        with zipfile.ZipFile(archive) as stored:
            entry = stored.getinfo('manifest.json')
            require(entry.compress_type == zipfile.ZIP_STORED and entry.compress_size == entry.file_size
                    and 0 < entry.file_size <= 65536 and entry.flag_bits == 0,
                    'manifest must be bounded stored bytes before any raw read')
            manifest_raw = stored.read(entry)
        storage = {'schema': 'troop_dds_stored_fit_trace/1', 'source': relative,
            'sha256': seal['archive']['sha256'], 'bytes': seal['archive']['bytes'],
            'manifestSHA256': hashlib.sha256(manifest_raw).hexdigest()}
        trace = {'pathBase': 'corpus_output', 'recordId': 'not-yet-selected'}
        for kind, leaf in (('input', 'input.jsonl'), ('output', 'output.jsonl'), ('receipt', 'receipt.json')):
            trace[kind] = {**seal['members'][leaf], 'storage': {**storage, 'member': leaf}}
        prior_job = evidence.generic['jobPrefix']
        evidence.generic = dict(evidence.generic, jobPrefix='jobs/' + lease['admit']['job'])
        try:
            input_rows, output_rows, _, _ = stored_trace(evidence, trace, recipe['fitter'])
            require(len(input_rows) >= 2 and len(output_rows) == len(input_rows) + 1,
                    'retained worker raw count/footer differs')
            first, returned = input_rows[1], output_rows[1]
            require(returned['candidates'], 'retained worker candidate set empty')
            selected = returned['candidates'][0]
            trace['recordId'] = first['id']
            option = {'fitInputTrace': trace, 'fitRequestSHA256': first['id'],
                'sourceNativePixelSHA256': returned['sourceRGBA_SHA256'],
                'originalAlphaBlockSHA256': [] if first['role'] == 'colour' else [returned['pairedAlpha_SHA256']],
                'budget': {key: input_rows[0][key] for key in ('configurations', 'starts', 'iterations')},
                'configuration': [selected[key] for key in ('mode', 'rotation', 'indexSelector')]}
            check_batch(evidence, option, bytes.fromhex(selected['payloadHex']), recipe['fitter'])
        finally:
            evidence.generic = dict(evidence.generic, jobPrefix=prior_job)
