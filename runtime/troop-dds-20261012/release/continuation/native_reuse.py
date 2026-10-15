"""Proposed explicit continuation dispatch; ordinary source69 /3 is untouched.

Copied helper bodies retain source69 checks. Diffs identify the only changes:
new historical source closure, explicit resource argument and new import ledger.
This module must receive the exact independently pinned frozen guard.
"""
import hashlib
import json
import re
from pathlib import Path
from prefix_ledger import _prefix_rows
from closed_prefix import SOURCE8, SOURCE_COMMIT, RECIPE_SHA, CHANGED_SOURCES, FRESH_SOURCE_COMMIT, FRESH_SOURCE8, ref, frame_adaptive_recipe

def page_batch_limit(guard, recipe, expected=None):
    """Select only from an independently admitted page authority, never a package."""
    require = guard.require
    if expected is None:
        require('fitBatchLimit' not in recipe, 'ordinary/legacy recipe cannot select larger batches')
        return 256
    require(type(expected) is dict and set(expected) == {
        'origin', 'sourceCommit', 'recipeSHA256', 'sourceBindings', 'sourceExport'}
        and expected['origin'] in ('historical', 'fresh')
        and recipe['sourceCommit'] == expected['sourceCommit']
        and recipe['sourceBindings'] == expected['sourceBindings'],
        'independently admitted recipe/source tuple required before batch policy')
    if expected['origin'] == 'historical':
        require(expected['sourceCommit'] == SOURCE_COMMIT and expected['recipeSHA256'] == RECIPE_SHA
                and expected['sourceBindings'] == SOURCE8 and 'fitBatchLimit' not in recipe,
                'historical source69 remains exact absent-field256')
        return 256
    require(type(expected['sourceCommit']) is str and expected['sourceCommit'] == FRESH_SOURCE_COMMIT
            and expected['recipeSHA256'] != RECIPE_SHA and expected['sourceBindings'] == FRESH_SOURCE8
            and type(recipe.get('fitBatchLimit')) is int and recipe['fitBatchLimit'] == 512,
            'fresh512 requires genuine independently admitted successor/recipe')
    return 512


def typed_page_source_authority(guard, evidence, proof, recipe, expected):
    """The reviewed caller selects origin; a package cannot choose old authority."""
    require = guard.require
    require(type(expected) is dict and set(expected) == {
        'origin', 'sourceCommit', 'recipeSHA256', 'sourceBindings', 'sourceExport'}
        and expected['origin'] in ('historical', 'fresh')
        and evidence.package.get('sourceAuthority') == expected,
        'independently selected exact page source authority required')
    bindings = expected['sourceBindings']
    require(type(bindings) is dict and set(bindings) == set(SOURCE8)
            and proof['sourceBindings'] == recipe['sourceBindings'] == bindings
            and proof['sourceCommit'] == recipe['sourceCommit'] == expected['sourceCommit']
            and proof['recipeSHA256'] == expected['recipeSHA256'], 'actual page source tuple differs')
    if expected['origin'] == 'historical':
        require(expected['sourceCommit'] == SOURCE_COMMIT and expected['recipeSHA256'] == RECIPE_SHA
                and bindings == SOURCE8, 'historical page identity was relabeled')
    else:
        require(re.fullmatch('[0-9a-f]{40}', expected['sourceCommit'])
                and expected['sourceCommit'] == FRESH_SOURCE_COMMIT
                and expected['recipeSHA256'] != RECIPE_SHA
                and bindings == FRESH_SOURCE8,
                'fresh page must use genuine three-source successor')
    ref(expected['sourceExport'])
    role = evidence.generic.get('sourceExport')
    require(role in evidence.inputs, 'actual export receipt role required')
    row, declared = evidence.inputs[role], expected['sourceExport']
    require(row['basis'] == 'proof-evidence' and row['sha256'] == declared['sha256']
            and row['bytes'] == declared['bytes'], 'actual export raw identity differs')
    exported = guard.t.codec_read(evidence.named(role, declared['sha256']))
    require(exported.get('schema') == 'troop_dds_committed_source_export/1'
            and exported['sourceCommit'] == expected['sourceCommit']
            and all(exported['sourceBindings'].get(guard.t.REL + '/conversion/' + name) == pin
                    for name, pin in bindings.items()), 'actual export does not bind exact executed source8')
    evidence.maximum_batch_records = page_batch_limit(guard, recipe, expected)
    return expected


def prefix_source_authority(guard, evidence, proof, recipe, gates, historical_before, source_authority=None):
    require = guard.require
    SOURCES = guard.SOURCES
    CODEC_ORIGINAL = guard.CODEC_ORIGINAL
    BATCH_RESOURCE_MODE = guard.BATCH_RESOURCE_MODE
    RESOURCE_MODE = guard.RESOURCE_MODE
    BATCH_RESOURCE_SCHEMA = guard.BATCH_RESOURCE_SCHEMA
    RESOURCE_SCHEMA = guard.RESOURCE_SCHEMA
    SCHEMA = guard.SCHEMA
    BUDGETS = guard.BUDGETS
    t = guard.t
    names = evidence.generic['sources']
    batched = recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3'
    allocated = batched or recipe.get('schema') == 'troop_dds_corpus_repair_recipe/2'
    sources = SOURCES | {'corpus_resource.py'} if allocated else SOURCES
    require(set(names) == sources and set(proof['sourceBindings']) == sources and recipe['sourceBindings'] == proof['sourceBindings'], 'exact executed-source closure differs')
    if source_authority is not None:
        typed_page_source_authority(guard, evidence, proof, recipe, source_authority)
    for filename, name in names.items():
        row = evidence.inputs[name]
        if source_authority is not None and source_authority['origin'] == 'historical' and filename in CHANGED_SOURCES:
            require(row['basis'] == 'proof-evidence' and row['source'].startswith('evidence/codec/')
                    and row['sha256'] == SOURCE8[filename]
                    and row.get('historicalSourceExport') == {'sourceCommit': SOURCE_COMMIT,
                        'receiptSHA256': source_authority['sourceExport']['sha256'],
                        'member': t.REL + '/conversion/' + filename},
                    'historical producer/resource must bind exact archived old export')
        else:
            require(row['basis'] == 'source-export' and row['source'] == t.REL + '/conversion/' + filename
                    and row['sha256'] == proof['sourceBindings'][filename]
                    and 'historicalSourceExport' not in row, 'executed producer import differs')
    codec = evidence.named(names['block_codec.py'])
    require(proof['codecIdentity'] == {'rawSHA256': t.sha(codec), 'originalNormalizedLFSHA256': hashlib.sha256(codec.read_bytes().replace(b'\r\n', b'\n')).hexdigest()}
            and proof['codecIdentity']['originalNormalizedLFSHA256'] == CODEC_ORIGINAL, 'raw export/original codec identity differs')
    require(proof['gateSettings'] == gates and proof['gateSettingsSHA256'] == recipe['gateSettingsSHA256'] == t.digest(gates), 'quality gates changed')
    adaptive = (frame_adaptive_recipe(recipe, source_authority,
                    engine_settings=t.literal_assignment(evidence.named(names['corpus_engine.py']), 'FRAME_ADAPTIVE_SETTINGS'))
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
    before = evidence.read('before')
    require(before and before == historical_before, 'new typed historical BEFORE/current authority join differs')
    t.check_codec_binding_inputs(evidence.inputs, evidence.package, evidence.package['producerProof'], before)


def replay_page(guard, paths, inputs, package, proof, target, item, gates, initial, final, historical_before, resource, bundle_root=None, *, source_authority=None):
    """Complete portable generic page check; all global release gates still apply."""
    require = guard.require
    BATCH_RESOURCE_SCHEMA = guard.BATCH_RESOURCE_SCHEMA
    RESOURCE_SCHEMA = guard.RESOURCE_SCHEMA
    SCHEMA = guard.SCHEMA
    KIND = guard.KIND
    Evidence = guard.Evidence
    alias_rows = guard.alias_rows
    check_build = guard.check_build
    check_frames = guard.check_frames
    replay_native = guard.replay_native
    original_pixels = guard.original_pixels
    t = guard.t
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
    prefix_source_authority(guard, evidence, proof, recipe, gates, historical_before, source_authority)
    evidence.maximum_batch_records = page_batch_limit(guard, recipe, source_authority)
    if allocated:
        require(resource is not None, 'explicit independently validated resource span required')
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
    return {**result, 'frameVisits': frame_count, 'historicalWholeRunAccepted': False,
            'scope': 'Typed source/resource dispatch plus unchanged native/pixel helpers; fresh quality and whole-corpus gates remain separate'}


def continuation_resource_ledger(guard, path, recipe, expected_bindings, expected_bounds, expected_scopes, *, manifest_sha256, cutoff=None, source_authority=None):
    """Independent delta replay; never rehash unchanged growing payload per row."""
    require = guard.require
    maximum_records = page_batch_limit(guard, recipe, source_authority)
    def stamp(path):
        if cutoff is None:
            return guard.stamp(path)
        # This snapshot is made by the sole serial coordinator while no worker
        # is active. Do not hold an immutable lock on its still-open ledger.
        identity = guard.t.codec_file_identity(path)
        sha = guard.t.sha(path)
        require(identity == guard.t.codec_file_identity(path), 'live serial snapshot changed')
        return sha, identity[0], identity[1]
    parse_bytes = guard.parse_bytes
    resource_policy = guard.resource_policy
    resource_digest = guard.resource_digest
    resource_upper = guard.resource_upper
    def batch_scope_event(row, *args):
        # Only the newly declared ledger envelope differs; scope/worker grammar
        # is validated unchanged by the frozen helper, with no raw-row rewrite.
        require(row['schema'] == 'troop_dds_allocated_continuation_ledger/1', 'new scope envelope')
        return guard.batch_scope_event(dict(row, schema='troop_dds_allocated_batch_ledger/1'), *args)
    batch_upper = guard.batch_upper
    BATCH_RESOURCE_MODE = guard.BATCH_RESOURCE_MODE
    TRACE_MEMBERS = guard.TRACE_MEMBERS
    t = guard.t
    def batch_phase_context(row, scope, mutable):
        if row['phase'] == 'import_page':
            require(scope is None and not mutable and row['stageScopeId'] is None and row['batch'] is None,
                    'import cannot adopt a cache/fit/batch owner')
        else:
            if maximum_records == 256:
                guard.batch_phase_context(row, scope, mutable)
            else:
                guard.batch_phase_context(row, scope, mutable, maximum_records=maximum_records)
    require(recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3' and recipe.get('resourceMode') == BATCH_RESOURCE_MODE, 'explicit batch recipe/3 required')
    require(path.stat().st_size <= 256 * 1024 ** 2, 'allocated ledger byte cap exceeded')
    files, directories, inventory_sha = {}, set(), None
    active, leases, settled, header, completed = None, {}, 0, None, False
    mutable, scope, scopes = {}, None, {}
    settled_batches = 0
    prefix = hashlib.sha256(); prefix_bytes = 0
    raw_before = stamp(path)
    last_row = None
    with path.open('rb') as stream:
        rows = stream if cutoff is None else _prefix_rows(stream, cutoff['bytes'], require)
        for sequence, raw in enumerate(rows):
            require(0 < len(raw) <= 4 * 1024 ** 2 and raw.endswith(b'\n') and not completed, 'ledger row/footer/size differs')
            row = parse_bytes(raw)
            last_row = row
            require(cutoff is None or row.get('event') != 'complete', 'snapshot cannot include full footer')
            require(raw == (json.dumps(row, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode(),
                    'ledger serialization/prefix identity differs')
            require(row['sequence'] == sequence and type(row['sequence']) is int, 'ledger sequence missing/duplicate/reordered')
            if sequence == 0:
                require(set(row) == {'event', 'schema', 'policy', 'allocationUnitBytes', 'sequence', 'policySHA256', 'bindings', 'continuationManifestSHA256'}
                        and row['continuationManifestSHA256'] == manifest_sha256
                        and row['event'] == 'header' and row['schema'] == 'troop_dds_allocated_continuation_ledger/1', 'ledger initial header differs')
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
                            or phase in ('job_setup_official', 'page_publish', 'import_page') and isinstance(job, str) and re.fullmatch('[0-9a-f]{64}', job) and stage is None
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
                                and row['schema'] == 'troop_dds_allocated_continuation_ledger/1'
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
                            and row['schema'] == 'troop_dds_allocated_continuation_complete/1' and row['passed'] is True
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
                    require((key in expected_bounds or row['phase'] == 'fit_batch') and row['schema'] == 'troop_dds_allocated_continuation_ledger/1', 'unallocated phase/job/stage')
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
    require(raw_before == stamp(path), 'continuation ledger changed during readback')
    if cutoff is None:
        require(completed, 'missing genuine continuation footer')
    else:
        require(type(cutoff['bytes']) is int and 0 < cutoff['bytes'] <= raw_before[1]
                and prefix_bytes == cutoff['bytes'] and prefix.hexdigest() == cutoff['sha256']
                and last_row['event'] == 'settle' and last_row['phase'] == 'checkpoint'
                and active is None and scope is None and not mutable
                and all(value['settle'] is not None for value in leases.values())
                and all(value['ended'] for value in scopes.values()), 'unclosed continuation checkpoint snapshot')
    return {'header': header, 'leases': leases, 'files': files, 'directories': sorted(directories),
            'settledLeases': settled, 'inventorySHA256': inventory_sha, 'sha256': raw_before[0], 'bytes': raw_before[1],
            'mode': 'allocated_continuation_stored_traces', 'scopes': scopes, 'settledFitBatches': settled_batches}
