"""Guarded serial corpus repair producer. Real execution requires a bound recipe.

No game, Unity or installation entrypoints are used. A failed stage retains RED
artifacts. Complete mappings are created only after all original corpus gates.
"""
import sys
sys.dont_write_bytecode = True
import os
for _thread_variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_thread_variable] = '1'
import argparse
import copy
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import time
import zipfile


RECIPE_SCHEMA = 'troop_dds_corpus_repair_recipe/1'
RESOURCE_RECIPE_SCHEMA = 'troop_dds_corpus_repair_recipe/2'
RESOURCE_MODE = 'allocated_stage_stored_traces'
BATCH_RECIPE_SCHEMA = 'troop_dds_corpus_repair_recipe/3'
BATCH_MODE = 'allocated_batch_stored_traces'
EVENT_ALLOWANCE = 8 * 1024 ** 2
FRAME_ROW_MAXIMUM_BYTES = 16384
FIRST_CONFIGS = [[4, 0, 0], [4, 0, 1], [5, 0, 0]]
ALL_CONFIGS = [[4, r, s] for r in range(4) for s in (0, 1)] + [[5, r, 0] for r in range(4)]
BUDGETS = [{'configurations': FIRST_CONFIGS, 'starts': 1, 'iterations': 1},
           {'configurations': FIRST_CONFIGS, 'starts': 6, 'iterations': 8},
           {'configurations': ALL_CONFIGS, 'starts': 12, 'iterations': 8}]
SOURCE_NAMES = {'corpus_producer.py', 'corpus_engine.py', 'corpus_repair.py', 'block_codec.py',
                'block_select.py', 'quality.py', 'pipeline.py'}
EXTERNAL_ROOT = 'D:/CodexWork/shcde-byzantine-mod/bc7-dds-20261012'


def require(value, message):
    if not value:
        raise ValueError(message)


def lexical(path):
    path = Path(path)
    require('..' not in path.parts, 'Raw parent traversal refused')
    result = Path(os.path.abspath(path))
    for item in (*reversed(result.parents), result):
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                'Symlink/reparse ancestry refused')
    return result


def sha(path):
    with lexical(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def original_codec_identity(path, original_lf_sha):
    """Raw export hash remains in sourceBindings; original mathematical source is LF-normalized."""
    data = lexical(path).read_bytes()
    require(digest(data.replace(b'\r\n', b'\n')) == original_lf_sha, 'Frozen original normalized codec changed')
    return {'rawSHA256': digest(data), 'originalNormalizedLFSHA256': original_lf_sha}


def check(path, expected):
    require(re.fullmatch('[0-9a-f]{64}', str(expected)) is not None and sha(path) == expected,
            'Exact bound input differs: ' + str(path))
    return lexical(path)


def inside(root, relative):
    require(isinstance(relative, str) and relative and not relative.startswith('/') and ':' not in relative
            and '\\' not in relative and all(part not in ('', '.', '..') for part in relative.split('/')),
            'Portable contained relative path required')
    path = lexical(root / relative)
    require(path.is_relative_to(root) and path.is_file(), 'Missing/escaped input')
    return path


def unique_object(rows):
    value = {}
    for key, item in rows:
        require(key not in value, 'Duplicate JSON field')
        value[key] = item
    return value


def parse(data):
    return json.loads(data, object_pairs_hook=unique_object,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def read_json(path):
    return parse(lexical(path).read_text(encoding='utf-8-sig'))


def write_json(path, value, maximum_bytes=None):
    path = lexical(path)
    require(not path.exists(), 'Output overwrite refused')
    data = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode('utf-8')
    if maximum_bytes is not None:
        require(len(data) <= maximum_bytes, 'Owned metadata exceeds admitted byte bound; retain RED')
    with path.open('xb') as stream:
        stream.write(data)


def stage_file(source, target, expected_sha, mode):
    source, target = map(lexical, (source, target))
    require(not target.exists() and source != target and mode in ('hardlink', 'copy'), 'Fresh stage file/mode required')
    check(source, expected_sha)
    if mode == 'hardlink':
        os.link(source, target)
    else:
        shutil.copyfile(source, target)
    check(target, expected_sha)
    check(source, expected_sha)


def replace_private_link(tree, candidate, target, expected_old_sha, mode='hardlink'):
    tree, candidate, target = map(lexical, (tree, candidate, target))
    require(target.is_relative_to(tree) and target != candidate and candidate.is_file(), 'Private link target escape/alias')
    check(target, expected_old_sha)
    target.unlink()
    stage_file(candidate, target, sha(candidate), mode)


def fast_result_contract(requests, rows, input_sha, worker_sha, runtime, codec):
    require(len(rows) == len(requests) + 2, 'Incomplete/extra fitter result records')
    budget = requests[0]['budget']
    first, footer = rows[0], rows[-1]
    require(type(first['records']) is int and type(footer['completed']) is int
            and first['schema'] == 'troop_dds_fast_bc7_fit_results/1'
            and first['inputSHA256'] == input_sha and first['binarySHA256'] == worker_sha and first['jitPolicy'] == '0'
            and first['runtimeVersion'] == runtime and first['pixelOrder'] == 'native-bottom-up-x+4*y'
            and first['records'] == len(requests) and all(first[k] == budget[k] for k in budget), 'Fitter header/binding differs')
    require(footer['schema'] == 'troop_dds_fast_bc7_batch_complete/1'
            and footer['inputSHA256'] == input_sha and footer['binarySHA256'] == worker_sha
            and footer['completed'] == len(requests), 'Missing fitter completion proof')
    output = []
    for request, row in zip(requests, rows[1:-1]):
        alpha = request['pairedOriginalAlphaNativeHex']
        require(row['id'] == request['id'] and row['sourceRGBA_SHA256'] == digest(bytes.fromhex(request['originalRGBANativeHex']))
                and row.get('pairedAlpha_SHA256') == (digest(bytes.fromhex(alpha)) if alpha is not None else None),
                'Fitter original source identity differs')
        options = []
        for candidate in row['candidates']:
            require(re.fullmatch('[0-9a-f]{128}', candidate['decodedNativeRGBAHex']), 'Malformed fitter decoder bytes')
            decoded = codec.decode(bytes.fromhex(candidate['payloadHex']))
            require(decoded.tobytes().hex() == candidate['decodedNativeRGBAHex'], 'Fitter/frozen native decoder differs')
            source = codec.np.frombuffer(bytes.fromhex(request['originalRGBANativeHex']), dtype=codec.np.uint8).reshape(4, 4, 4)
            require(candidate['hardAlpha'] == codec.hard_alpha(source[:, :, 3], decoded[:, :, 3]), 'Fitter hard-alpha fields differ')
            require(all(type(candidate[k]) in (int, float) and math.isfinite(candidate[k]) and candidate[k] >= 0
                        for k in ('objective', 'fitObjective')), 'Invalid fitter objective')
            difference = decoded.astype(float) - source.astype(float)
            weights = codec.np.ones((4, 4, 4), dtype=float)
            if request['role'] == 'colour':
                weights[:, :, :3] = source[:, :, 3:4].astype(float) / 255.
                weights[:, :, 3] = 16.
            else:
                paired = codec.np.frombuffer(bytes.fromhex(alpha), dtype=codec.np.uint8).reshape(4, 4)
                weights[:, :, :2] = (paired[:, :, None].astype(float) / 255.) ** 2
                weights[:, :, 2], weights[:, :, 3] = .01, .05
            objective = float(codec.np.sum(difference * difference * weights))
            require(math.isclose(objective, candidate['objective'], rel_tol=1e-9, abs_tol=1e-6), 'Fitter original-weight objective differs')
            options.append({k: candidate[k] for k in ('payloadHex', 'mode', 'rotation', 'indexSelector')})
        output.append({'id': row['id'], 'options': options})
    return output


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def disk_gate(output, policy, temporary_bytes):
    require(type(policy['reserveBytes']) is int and policy['reserveBytes'] >= 1024 ** 3,
            'At least 1-GiB free disk reserve required')
    require(type(temporary_bytes) is int and 0 < temporary_bytes <= 2 * 1024 ** 3,
            'Temporary disk bytes must be positive, integral and bounded at 2 GiB')
    probe = lexical(output)
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    require(shutil.disk_usage(probe).free >= policy['reserveBytes'] + temporary_bytes,
            'Private repair disk preflight failed; retain RED')


def computed_disk_plan(jobs, mapping, records, baseline, maximum_blocks, final_frame_visits):
    """Conservative cumulative logical-byte ceilings; no compression saving assumed."""
    raw_official = archives = inputs = alpha = final_jobs = requests = failed_frames = 0
    maximum_page = 0
    for job in jobs:
        width, height = job['physical_dimensions']
        require(type(width) is int and type(height) is int and 0 < max(width, height) <= 4096,
                'Bounded physical dimensions required for resource plan')
        page = width * height
        maximum_page = max(maximum_page, page)
        raw_official += 6 * (page + 148)
        archives += 6 * (page + page // 1000 + 65536)  # bounded deflate expansion and ZIP metadata
        inputs += page * 4 + page // 100 + 65536  # lossless private PNG worst-case overhead
        contexts = max(1, len(job['paired_original_colour_sha256'])) if job['role'] == 'mask' else 1
        alpha += contexts * page if job['role'] == 'mask' else 0
        requests += min(maximum_blocks, page // 16) * contexts
        final_jobs += page + 148
        failed_frames += sum(a['context']['frameContext']['rowCount'] for a in job['aliases'])
    converted = {r['source'] for r in mapping['files']}
    tree = sum(r['payloadBytes'] + 148 for r in mapping['files'])
    tree += sum((baseline / path).stat().st_size for path in records if path not in converted)
    # Exact fixed stage candidate maxima:3 +27 +108; cache + raw response remain retained.
    options = requests * 138
    cache = options * 160 + requests * 3 * 2048 + 64 * 1024 ** 2
    fit_proofs = options * 640 + requests * 3 * 1024
    frames = (failed_frames * 5 + final_frame_visits) * 16384
    owned_proofs = requests * 4096
    temporary = maximum_page * 12 + 128 * 1024 ** 2
    components = {'officialRawDDSBytes': raw_official, 'officialArchiveCeilingBytes': archives,
                  'privatePhysicalPngCeilingBytes': inputs, 'originalAlphaCacheBytes': alpha,
                  'finalCandidateTreeBytes': tree, 'retainedRepairedDDSBytes': final_jobs,
                  'fitCacheCeilingBytes': cache, 'fitProofCeilingBytes': fit_proofs,
                  'frameReportCeilingBytes': frames, 'ownedSelectedProofCeilingBytes': owned_proofs,
                  'peakTemporaryBytes': temporary}
    total = sum(v for k, v in components.items() if k != 'officialRawDDSBytes')
    return {'schema': 'troop_dds_corpus_disk_plan/1', **components, 'maximumAdditionalBytes': total,
            'compressionSavingsAssumed': False, 'hardlinkSavingsAssumed': False,
            'maximumBlocksPerStage': maximum_blocks, 'requestCeilingPerStage': requests}


def complete_disk_gate(output, policy, computed):
    disk_gate(output, policy, policy['temporaryBytes'])
    require(type(policy['maximumAdditionalBytes']) is int
            and computed['maximumAdditionalBytes'] <= policy['maximumAdditionalBytes'] <= 1024 ** 4
            and policy['temporaryBytes'] >= computed['peakTemporaryBytes'], 'Declared disk plan understates bounded cumulative work')
    probe = lexical(output)
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    require(shutil.disk_usage(probe).free >= policy['reserveBytes'] + policy['maximumAdditionalBytes'],
            'Complete private archive/cache/proof/final-tree disk plan does not fit; no output permitted')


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


def resource_phase_bounds(phase, state, job=None, stage=None, batch=None, publication=None):
    """Raw conservative ceilings; no compression or hardlink saving credited."""
    recipe = state['recipe']
    temporary = recipe['diskPolicy']['temporaryBytes']
    logical, files, directories = EVENT_ALLOWANCE, 0, 0
    if phase == 'shared_tree':
        paths = {r['target']: r['payloadBytes'] + 148 for r in state['mapping']['files']}
        converted = {r['source'] for r in state['mapping']['files']}
        paths.update({p: (state['baseline'] / p).stat().st_size for p in state['records'] if p not in converted})
        parents = {'art'}
        for path in paths:
            parents.update('art/' + p.as_posix() for p in Path(path).parents if p != Path('.'))
        logical += sum(paths.values()) + temporary
        files, directories = len(paths) + 2, len(parents)
    elif phase == 'checkpoint':
        logical += len(state['mapping']['files']) * 65536 + 65536
        files = 1
    elif phase == 'finalizer':
        logical += (state['final_frame_visits'] * FRAME_ROW_MAXIMUM_BYTES
                    + len(state['mapping']['files']) * 65536 + 128 * 1024 ** 2 + temporary)
        files, directories = 180, 0
    elif phase in ('fit_stage_open', 'fit_batch', 'fit_stage_close'):
        require(recipe.get('schema') == BATCH_RECIPE_SCHEMA and type(stage) is int and 0 <= stage < 3,
                'Explicit per-batch recipe/canonical stage required')
        logical += 3 * recipe['diskPolicy']['cacheMaximumBytes'] + 4 * 1024 ** 2 + temporary
        files, directories = 5, 1
        if phase == 'fit_batch':
            require(type(batch) is dict, 'Bound actual batch metadata required')
            raw = batch['inputMaximumBytes'] + batch['outputMaximumBytes'] + 1024 ** 2 + 8192
            logical += 2 * raw + 65536 + 518
            files, directories = 10, 2
    else:
        require(job is not None, 'Bound job required for resource phase')
        width, height = job['physical_dimensions']
        page, blocks = width * height, width * height // 16
        contexts = max(1, len(job['paired_original_colour_sha256'])) if job['role'] == 'mask' else 1
        frames = sum(a['context']['frameContext']['rowCount'] for a in job['aliases'])
        if phase == 'job_setup_official':
            logical += (6 * (page + 148) + 6 * (page + page // 1000 + 65536)
                        + page * 4 + page // 100 + 65536
                        + (contexts * page if job['role'] == 'mask' else 0) + 6 * 1024 ** 2 + temporary)
            files, directories = contexts + 21, 8
        elif phase == 'frame_gate':
            logical += frames * FRAME_ROW_MAXIMUM_BYTES * 2 + 65536
            files = 2
        elif phase == 'fit':
            require(type(stage) is int and 0 <= stage < 3, 'Canonical fit stage required')
            count = min(recipe['maximumBlocksPerStage'], blocks)
            requests, batches = count * contexts, math.ceil(count / 256) * contexts
            candidates = (3, 27, 108)[stage]
            row_max = (202 if job['role'] == 'colour' else 264) + 452 * candidates
            input_row = 231 if job['role'] == 'colour' else 281
            raw = requests * (row_max + input_row) + batches * (1024 + 238 + 1024 ** 2 + 8192)
            #All four raw members AND their stored archive, SQLite main/journal/temp and ledger deltas.
            logical += (2 * raw + batches * (65536 + 4096 + EVENT_ALLOWANCE)
                        + 3 * recipe['diskPolicy']['cacheMaximumBytes'] + 4 * 1024 ** 2 + temporary)
            files, directories = batches * 5 + 5, batches + 1
        elif phase == 'page_publish':
            owned_row = 16384 + 160 * len(job['aliases'])
            selected_metadata = blocks * owned_row * 3
            if publication is not None:
                require(recipe.get('schema') == BATCH_RECIPE_SCHEMA, 'Selected publication bounds require recipe/3')
                require(all(type(publication[key]) is int for key in ('physicalBlocks', 'selectedOptionCount', 'ownedSelectedBlockCount', 'selectedOptionsReceiptBytes'))
                        and publication['physicalBlocks'] == blocks
                        and 0 <= publication['ownedSelectedBlockCount'] <= blocks
                        and 6 <= publication['selectedOptionCount'] <= blocks + 7
                        and publication['selectedOptionCount'] - publication['ownedSelectedBlockCount'] in (6, 7)
                        and 0 < publication['selectedOptionsReceiptBytes'] <= 2 * owned_row * publication['selectedOptionCount'],
                        'Publication count/metadata byte seal differs')
                selected_metadata = (publication['ownedSelectedBlockCount'] * owned_row * 3
                                     + publication['selectedOptionsReceiptBytes'] * 3)
            logical += (page + 148 + page // 4 + selected_metadata
                        + frames * FRAME_ROW_MAXIMUM_BYTES + len(json.dumps(job).encode()) * 4
                        + 16 * 1024 ** 2 + temporary)
            files = 6
        else:
            raise ValueError('Unknown resource phase')
    return {'logicalBytes': logical, 'fileSlots': files, 'directorySlots': directories}


def begin_fit_scope(state, job, stage):
    ledger = state['resource_ledger']
    count = min(state['recipe']['maximumBlocksPerStage'], job['physical_dimensions'][0] * job['physical_dimensions'][1] // 16)
    contexts = max(1, len(job['paired_original_colour_sha256'])) if job['role'] == 'mask' else 1
    ledger.begin_fit_scope(job['source_sha256'], stage, job['role'], count * contexts,
                           math.ceil(count / 256) * contexts, BUDGETS[stage])
    admit_phase(state, 'fit_stage_open', job, stage)


def admit_phase(state, phase, job=None, stage=None, publication=None):
    ledger = state.get('resource_ledger')
    if ledger is not None:
        bound = resource_phase_bounds(phase, state, job, stage, publication=publication)
        ledger.admit(phase, bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'],
                     job['source_sha256'] if job else None, stage)


def settle_phase(state):
    if state.get('resource_ledger') is not None:
        state['resource_ledger'].settle()


def close_job_cache(state, cache, stage_error, job=None):
    """Keep the first stage cause; cleanup faults remain separate RED evidence."""
    ledger = state.get('resource_ledger')
    if ledger is None:
        if cache is not None:
            cache.close()  #The original /1 cleanup contract is unchanged.
        return
    first_cleanup_error, cache_closed = None, True
    cleanup_close_lease, mutable_closed = False, False
    def cleanup_error_text(error):
        try:
            return str(error)[:2048]
        except BaseException:
            return 'Cleanup exception text unavailable'
    def record(scope, error):
        nonlocal first_cleanup_error
        if first_cleanup_error is None:
            first_cleanup_error = error
        try:
            rows = state.setdefault('resource_cleanup_errors', [])
            if len(rows) < 2:
                rows.append({'scope': scope, 'type': type(error).__name__[:256],
                             'error': cleanup_error_text(error)})
        except BaseException:
            pass  #Diagnostic failure must not skip release or replace the retained error.
    if (cache is not None and state.get('batch_mode') and ledger.active is None
            and ledger.stage_scope is not None and ledger.mutable):
        try:
            require(job is not None and job['source_sha256'] == ledger.stage_scope['job'],
                    'Cleanup close lease requires exact current job')
            admit_phase(state, 'fit_stage_close', job, ledger.stage_scope['stage'])
            cleanup_close_lease = True
        except BaseException as error:
            record('fit_stage_close.admit', error)
    if cache is not None:
        try:
            cache.close()
        except BaseException as error:
            cache_closed = False
            record('cache.close', error)
            for secondary in getattr(cache, 'resource_close_errors', [])[:1]:
                rows = state.setdefault('resource_cleanup_errors', [])
                if len(rows) < 2:
                    rows.append({'scope': 'cache.connection.close', **secondary})
    if ledger.mutable and cache_closed:
        try:
            ledger.close_mutable_cache()
            mutable_closed = True
        except BaseException as error:
            record('mutable_close', error)
    if cleanup_close_lease and mutable_closed:
        try:
            settle_phase(state)
            ledger.end_fit_scope()
        except BaseException as error:
            record('fit_stage_close.finish', error)
    if stage_error is None and first_cleanup_error is not None:
        raise first_cleanup_error


def fit_batch_record_limit(recipe):
    value = recipe.get('fitBatchLimit', 256)
    require(type(value) is int and value in (256, 512)
            and (value == 256 or recipe.get('schema') == BATCH_RECIPE_SCHEMA),
            'Only explicit allocated-batch recipe may request512; legacy limit remains256')
    return value


def fit_batch_limits(requests, maximum_records=256):
    """Fixed managed JSON grammar bounds, including escaped generic ASCII IDs.

    Candidate maxima are 3/27/108 for the three reviewed budgets; 138 is their
    cumulative sum, never a single batch. No compression or memory saving is
    inferred from these serialized byte bounds.
    """
    require(type(maximum_records) is int and maximum_records in (256, 512)
            and isinstance(requests, list) and 1 <= len(requests) <= maximum_records,
            'Bounded actual fit requests required')
    budget = requests[0]['budget']
    require(type(budget) is dict and set(budget) == {'configurations', 'starts', 'iterations'}
            and type(budget['starts']) is int and type(budget['iterations']) is int
            and type(budget['configurations']) is list
            and all(type(row) is list and len(row) == 3 and all(type(v) is int for v in row)
                    for row in budget['configurations'])
            and budget in BUDGETS and all(row['budget'] == budget for row in requests),
            'Mixed/malformed/unapproved fit budget')
    stage = BUDGETS.index(budget)
    candidates = (3, 27, 108)[stage]
    # Actual Program.cs header + footer: hashes64, count<=512, bounded counters,
    # canonical configuration arrays and two finite nonnegative double slots.
    output_bytes = ((698, 699, 773) if maximum_records == 256 else (699, 700, 773))[stage]
    header = {'schema': 'troop_dds_fast_bc7_fit_batch/1', 'pixelOrder': 'native-bottom-up-x+4*y',
              'records': len(requests), **budget}
    input_bytes = len(json.dumps(header, separators=(',', ':')).encode('utf-8')) + 1
    maximum_row, ids = 0, set()
    for request in requests:
        member_budget = request['budget']
        require(type(member_budget) is dict and set(member_budget) == set(budget)
                and type(member_budget['starts']) is int and type(member_budget['iterations']) is int
                and type(member_budget['configurations']) is list
                and all(type(row) is list and len(row) == 3 and all(type(v) is int for v in row)
                        for row in member_budget['configurations']) and member_budget == budget,
                'Every request must have the same canonical typed budget')
        identifier, role = request['id'], request['role']
        require(type(identifier) is str and 1 <= len(identifier) <= 240
                and all(33 <= ord(c) <= 126 for c in identifier) and identifier not in ids,
                'Unique bounded visible ASCII fit id required')
        ids.add(identifier)
        require(role in ('colour', 'mask') and type(request['originalRGBANativeHex']) is str
                and re.fullmatch('[0-9a-f]{128}', request['originalRGBANativeHex']) is not None,
                'Exact original native RGBA hex required')
        alpha = request['pairedOriginalAlphaNativeHex']
        require(role == 'colour' and alpha is None or role == 'mask' and type(alpha) is str
                and re.fullmatch('[0-9a-f]{32}', alpha) is not None, 'Original paired-alpha role/shape differs')
        # SHA64 IDs need no escaping; arbitrary visible ASCII may use six bytes
        # per character under the managed default JSON encoder.
        id_width = 64 if re.fullmatch('[0-9a-f]{64}', identifier) else 6 * len(identifier)
        row_bytes = (202 if role == 'colour' else 264) - 64 + id_width + 452 * candidates
        maximum_row = max(maximum_row, row_bytes)
        output_bytes += row_bytes
        item = {'id': identifier, 'role': role, 'rgbaHex': request['originalRGBANativeHex']}
        if role == 'mask':
            item['pairedAlphaHex'] = alpha
        input_bytes += len(json.dumps(item, separators=(',', ':')).encode('utf-8')) + 1
    require(maximum_row <= 262144 and input_bytes <= 64 * 1024 ** 2
            and output_bytes <= 64 * 1024 ** 2, 'Fit batch grammar exceeds protocol cap')
    return {'records': len(requests), 'maxCandidatesPerRecord': candidates, 'maximumInputBytes': input_bytes,
            'maximumOutputBytes': output_bytes, 'maximumOutputRowBytes': maximum_row}


def capture_fit_output(path, limits):
    """Hash and parse the same single bounded capture, never reopened parse bytes."""
    path = lexical(path)
    require(path.is_file() and 0 < path.stat().st_size <= limits['maximumOutputBytes'],
            'Fitter output exceeds budget-aware byte bound')
    with path.open('rb') as stream:
        data = stream.read(limits['maximumOutputBytes'] + 1)
    require(0 < len(data) <= limits['maximumOutputBytes'] and data.endswith(b'\n') and b'\r' not in data,
            'Bounded exact LF fitter output required')
    lines = data.split(b'\n', limits['records'] + 2)
    require(len(lines) == limits['records'] + 3 and lines[-1] == b''
            and all(0 < len(line) <= 262144 for line in lines[:-1]), 'Fitter record count/line cap differs')
    result_sha = digest(data)
    rows = [parse(line.decode('utf-8')) for line in lines[:-1]]
    require(all(len(line) + 1 <= limits['maximumOutputRowBytes'] for line in lines[1:-2]),
            'Fitter output record exceeds fixed candidate grammar')
    require(all(type(row.get('candidates')) is list and 1 <= len(row['candidates']) <= limits['maxCandidatesPerRecord']
                for row in rows[1:-1]), 'Fitter candidate count exceeds budget-aware bound')
    return rows, result_sha


class FastFitter:
    """Exact FastBc7Fitter JSONL protocol; one bounded worker per multi-block batch."""
    def __init__(self, binding, folder, memory_sampler, codec):
        self.binding, self.folder, self.memory_sampler, self.codec = binding, folder, memory_sampler, codec
        self.counter = 0
        self.maximum_batch_records = 256
        self.resource_ledger, self.resource_module = None, None
        required = {'kind', 'worker', 'dotnet', 'binarySHA256', 'runtimeVersion', 'buildReceiptSHA256', 'buildReceipt'}
        require(required <= set(binding) and binding['kind'] == 'reviewed_managed_fast_fitter',
                'Complete reviewed fitter provenance required')
        for key in ('binarySHA256', 'buildReceiptSHA256'):
            require(re.fullmatch('[0-9a-f]{64}', str(binding[key])), 'Malformed fitter provenance hash')
        build_path = check(binding['buildReceipt'], binding['buildReceiptSHA256'])
        build_receipt = read_json(build_path)
        require(build_receipt.get('schema') == 'troop_dds_fast_bc7_build/1' and build_receipt.get('passed') is True
                and build_receipt['sourceBefore'] == build_receipt['sourceAfter']
                and build_receipt['toolchainBefore'] == build_receipt['toolchainAfter']
                and build_receipt['sourceAndCompilerRuntimeStable'] is True
                and build_receipt['nugetDependencies'] == [], 'Actual stable fitter build receipt required')
        self.files = {str(build_path): binding['buildReceiptSHA256']}
        for category in ('sourceBefore', 'toolchainBefore', 'artifacts'):
            require(build_receipt[category], 'Incomplete actual fitter build inventory')
            for path, row in build_receipt[category].items():
                key = str(lexical(path))
                require(key not in self.files and type(row['bytes']) is int and row['bytes'] >= 0
                        and lexical(path).stat().st_size == row['bytes'], 'Fitter inventory alias/length differs: ' + str(path))
                self.files[key] = row['sha256']
        for path, expected in self.files.items():
            check(path, expected)
        self.worker, self.dotnet = lexical(binding['worker']), lexical(binding['dotnet'])
        require(binding['runtimeVersion'] == '9.0.13', 'Exact reviewed runtime version required')
        require(str(self.worker) in self.files and str(self.dotnet) in self.files
                and self.files[str(self.worker)] == binding['binarySHA256']
                and lexical(build_receipt['binary']) == self.worker
                and build_receipt['binarySHA256'] == binding['binarySHA256'], 'Worker/runtime not pinned')
        self.critical_files = {str(self.dotnet), *build_receipt['artifacts']}
        self.stamps = {path: self.stamp(path) for path in self.files}
        self.identity = binding

    @staticmethod
    def stamp(path):
        value = lexical(path).stat()
        return (value.st_size, value.st_mtime_ns, value.st_ctime_ns, value.st_dev, value.st_ino)

    def boundary(self, complete=False):
        for path, expected in self.files.items():
            require(self.stamp(path) == self.stamps[path], 'Fitter source/compiler/runtime file metadata drift')
            if complete or path in self.critical_files:
                check(path, expected)

    def fit_batch(self, requests):
        limits = fit_batch_limits(requests, self.maximum_batch_records)
        if self.resource_ledger is not None:
            if isinstance(self.resource_ledger, self.resource_module.BatchLedger):
                self.resource_ledger.maximum_batch_records = self.maximum_batch_records
                scope = self.resource_ledger.stage_scope
                require(scope is not None and all(r['role'] == scope['role'] for r in requests)
                        and requests[0]['budget'] == scope['budget'], 'Fitter batch differs from live job/role/budget scope')
                batch = {'index': scope['usedBatches'], 'recordCount': len(requests), 'role': scope['role'],
                    'requestIdsSHA256': self.resource_module.binding_hash([r['id'] for r in requests]),
                    'inputMaximumBytes': limits['maximumInputBytes'], 'outputMaximumBytes': limits['maximumOutputBytes']}
                bound = resource_phase_bounds('fit_batch', self.resource_state, stage=scope['stage'], batch=batch)
                self.resource_ledger.admit_fit_batch(bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'],
                                                     scope['job'], scope['stage'], batch)
            else:
                require(self.resource_ledger.active is not None and self.resource_ledger.active['phase'] == 'fit'
                        and self.resource_ledger.active['stage'] == BUDGETS.index(requests[0]['budget']),
                        'Fitter requires exact active canonical stage lease before batch writes')
                raw_upper = (limits['maximumInputBytes'] + limits['maximumOutputBytes'] + 1024 ** 2 + 8192)
                self.resource_ledger.ensure_write(2 * raw_upper + 65536 + 4096, 5, 1)
        budget = requests[0]['budget']
        total_start, phases = time.monotonic(), {}
        phase_start = time.monotonic()
        self.boundary()
        phases['boundaryBefore'] = time.monotonic() - phase_start
        folder = self.folder / ('batch-' + str(self.counter).zfill(6))
        self.counter += 1
        folder.mkdir(parents=True, exist_ok=False)
        source, result = folder / 'input.jsonl', folder / 'output.jsonl'
        header = {'schema': 'troop_dds_fast_bc7_fit_batch/1', 'pixelOrder': 'native-bottom-up-x+4*y',
                  'records': len(requests), **budget}
        with source.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(json.dumps(header, separators=(',', ':')) + '\n')
            for row in requests:
                item = {'id': row['id'], 'role': row['role'], 'rgbaHex': row['originalRGBANativeHex']}
                if row['role'] == 'mask':
                    item['pairedAlphaHex'] = row['pairedOriginalAlphaNativeHex']
                stream.write(json.dumps(item, separators=(',', ':')) + '\n')
        input_sha = sha(source)
        require(source.stat().st_size == limits['maximumInputBytes'], 'Fitter input differs from serialized admission')
        command = [str(self.dotnet), 'exec', '--fx-version', '9.0.13', '--roll-forward', 'Disable',
                   str(self.worker), 'fit', '--input', str(source), '--output', str(result)]
        start, peak = time.monotonic(), {}
        with (folder / 'worker.log').open('x', encoding='utf-8') as log:
            child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                     env=dict(os.environ, DOTNET_EnableDiagnostics='0', DOTNET_TieredCompilation='0',
                                              DOTNET_ROLL_FORWARD='Disable', DOTNET_CLI_TELEMETRY_OPTOUT='1'))
            while child.poll() is None:
                for key, value in (self.memory_sampler(child) or {}).items():
                    peak[key] = max(peak.get(key, 0), value)
                if time.monotonic() - start > 120 or peak.get('observedOsPeakCommitBytes', 0) > 1024 ** 3:
                    child.kill()
                    child.wait()
                    raise ValueError('Only private fitter child stopped after resource cap; retain RED')
                time.sleep(.02)
        phases['worker'] = time.monotonic() - start
        require(child.returncode == 0, 'Fitter failed; retain bounded worker log')
        phase_start = time.monotonic()
        rows, result_sha = capture_fit_output(result, limits)
        log_path = folder / 'worker.log'
        require(log_path.stat().st_size <= 8192, 'Worker summary log exceeds fixed protocol')
        with log_path.open('rb') as stream:
            log_bytes = stream.read(8193)
        require(len(log_bytes) <= 8192, 'Captured worker summary exceeds fixed byte cap')
        summary_lines = log_bytes.splitlines()
        require(len(summary_lines) == 1, 'Exactly one actual worker summary required')
        summary = parse(summary_lines[0].decode('utf-8'))
        require(type(summary) is dict and set(summary) == {'completed', 'candidates', 'fitSeconds', 'outputSHA256'}
                and type(summary['completed']) is int and type(summary['candidates']) is int
                and type(summary['fitSeconds']) in (int, float) and math.isfinite(summary['fitSeconds'])
                and summary['fitSeconds'] >= 0
                and summary.get('completed') == len(requests) and summary.get('outputSHA256') == result_sha
                and summary.get('candidates') == sum(len(row['candidates']) for row in rows[1:-1]),
                'Captured output differs from actual worker summary hash')
        output = fast_result_contract(requests, rows, input_sha, self.binding['binarySHA256'], self.binding['runtimeVersion'], self.codec)
        phases['captureAndValidation'] = time.monotonic() - phase_start
        check(source, input_sha)
        phase_start = time.monotonic()
        self.boundary()
        phases['boundaryAfter'] = time.monotonic() - phase_start
        receipt_path = folder / 'receipt.json'
        receipt = {'schema': 'troop_dds_corpus_fit_batch_receipt/1',
                   'inputSHA256': input_sha, 'outputSHA256': result_sha, 'command': command,
                   'elapsedSeconds': time.monotonic() - start, 'observedWorkerPeak': peak,
                   'binding': self.binding, 'completePageProof': False, 'phaseSeconds': phases}
        expected_receipt = (json.dumps(receipt, indent=2, allow_nan=False) + '\n').encode('utf-8')
        if self.resource_ledger is not None:
            write_json(receipt_path, receipt, 1024 ** 2)
        else:
            write_json(receipt_path, receipt)
        require(receipt_path.stat().st_size == len(expected_receipt), 'Generated receipt byte length changed')
        with receipt_path.open('rb') as stream:
            receipt_bytes = stream.read(len(expected_receipt) + 1)
        require(receipt_bytes == expected_receipt, 'Captured receipt differs from generated exact bytes')
        receipt_sha = digest(receipt_bytes)
        traces = {'input': {'source': source.relative_to(self.folder.parent).as_posix(), 'sha256': input_sha},
                  'output': {'source': result.relative_to(self.folder.parent).as_posix(), 'sha256': result_sha},
                  'receipt': {'source': receipt_path.relative_to(self.folder.parent).as_posix(), 'sha256': receipt_sha}}
        phase_start = time.monotonic()
        check(source, input_sha)
        check(result, result_sha)
        check(receipt_path, receipt_sha)
        check(log_path, digest(log_bytes))
        closed_cache_anchor = None
        if self.resource_ledger is not None:
            expected = {name: {'source': path.relative_to(self.folder.parent).as_posix(),
                              'sha256': value, 'bytes': path.stat().st_size}
                        for name, path, value in [('input.jsonl', source, input_sha), ('output.jsonl', result, result_sha),
                                                 ('receipt.json', receipt_path, receipt_sha),
                                                 ('worker.log', log_path, digest(log_bytes))]}
            batch_mode = isinstance(self.resource_ledger, self.resource_module.BatchLedger)
            sealed = self.resource_module.seal_batch(self.folder.parent, folder, self.resource_ledger,
                {'input.jsonl': limits['maximumInputBytes'], 'output.jsonl': limits['maximumOutputBytes'],
                 'receipt.json': self.resource_module.RECEIPT_MAXIMUM_BYTES, 'worker.log': 8192}, expected,
                cache_anchor=batch_mode)
            if batch_mode:
                traces, closed_cache_anchor = sealed
            else:
                traces = sealed
        for row in output:
            row['provenance'] = {'recordId': row['id'], **copy.deepcopy(traces), 'pathBase': 'corpus_output'}
        if self.resource_ledger is not None and isinstance(self.resource_ledger, self.resource_module.BatchLedger):
            #The child exited zero, its log handle closed, raw4 were verified,
            #and the sole retained ZIP was verified before entering serial cache.put.
            self.resource_ledger.begin_cache_writes(folder, len(requests), closed_cache_anchor)
        self.last_batch_timing = {**phases, 'closingTraceVerification': time.monotonic() - phase_start,
                                  'total': time.monotonic() - total_start}
        return output

    def complete_batch(self):
        if self.resource_ledger is not None and isinstance(self.resource_ledger, self.resource_module.BatchLedger):
            require(self.resource_ledger.can_seal_batch(), 'Engine completion requires same active batch after cache.put')
            self.resource_ledger.settle()


def preflight(args):
    root, recipe_path, sources, output = map(lexical, (args.root, args.recipe, args.source_dir, args.out))
    require(root.name == 'bc7-dds-20261012' and root.parent.name == '_work', 'Isolated work root required')
    check(recipe_path, args.recipe_sha256)
    recipe = read_json(recipe_path)
    batch_mode = recipe.get('schema') == BATCH_RECIPE_SCHEMA
    maximum_batch_records = fit_batch_record_limit(recipe)
    resource_mode = recipe.get('schema') in (RESOURCE_RECIPE_SCHEMA, BATCH_RECIPE_SCHEMA)
    require(recipe.get('schema') in (RECIPE_SCHEMA, RESOURCE_RECIPE_SCHEMA, BATCH_RECIPE_SCHEMA) and recipe.get('sourceCommit') == args.source_commit
            and re.fullmatch('[0-9a-f]{40}', args.source_commit), 'Bound committed corpus recipe required')
    require((recipe.get('resourceMode') == (BATCH_MODE if batch_mode else RESOURCE_MODE) if resource_mode else 'resourceMode' not in recipe)
            and set(recipe['sourceBindings']) == SOURCE_NAMES | ({'corpus_resource.py'} if resource_mode else set()),
            'Complete explicit resource mode/source inventory required')
    require(sources == lexical(__file__).parent, 'Run the exact bound producer export')
    source_paths = {name: check(inside(sources, name), value) for name, value in recipe['sourceBindings'].items()}
    named = {key: check(inside(root, row['source']), row['sha256']) for key, row in recipe['namedInputs'].items()}
    require({'baselineIndex', 'mapping', 'cohorts', 'assetCensus', 'registryAudit'} <= set(named), 'Missing corpus input identities')
    candidate_root = lexical(root / recipe['candidateInput'])
    require(candidate_root.is_relative_to(root) and candidate_root.is_dir(), 'Candidate input must stay in isolated work root')
    output_root = lexical(recipe['outputRoot'])
    require(output_root == root or output_root == lexical(EXTERNAL_ROOT), 'Only the C work root or exact authorized D namespace is allowed')
    require(recipe['treeMode'] == ('copy' if resource_mode or output_root == lexical(EXTERNAL_ROOT) else 'hardlink'), 'Explicit output filesystem staging mode differs')
    namespace = output_root / 'conversion/corpus-repairs'
    require(output != namespace and output.is_relative_to(namespace) and not output.exists(), 'Fresh private corpus-repairs child required')
    for path in [*named.values(), *source_paths.values(), recipe_path]:
        require(not path.is_relative_to(output) and not output.is_relative_to(path), 'Output/input overlap refused')
    before = {str(p): sha(p) for p in [*named.values(), *source_paths.values(), recipe_path]}
    # Enumerated dependency files are checked BEFORE executing NumPy/Pillow imports.
    dependency_files = recipe['dependencyFiles']
    require(dependency_files and len({str(lexical(r['path'])).casefold() for r in dependency_files}) == len(dependency_files),
            'Complete distinct decoder dependency inventory required')
    for row in dependency_files:
        path = check(row['path'], row['sha256'])
        before[str(path)] = row['sha256']
    engine = load_module(source_paths['corpus_engine.py'], 'corpus_engine_bound')
    planner = load_module(source_paths['corpus_repair.py'], 'corpus_planner_bound')
    census, mapping = read_json(named['cohorts']), read_json(named['mapping'])
    for relative, expected in census['inputs'].items():
        path = check(inside(root.parent.parent, relative), expected)
        require(path.is_relative_to(root), 'Census input escaped isolated work root')
        before[str(path)] = expected
    plan = planner.build_plan(census, mapping,
                             [{'mode': m, 'rotation': r, 'indexSelector': s} for m, r, s in FIRST_CONFIGS],
                             {'cohorts': sha(named['cohorts']), 'mapping': sha(named['mapping'])})
    require(recipe['expectedCounts'] == plan['counts'], 'Exact corpus/job count scope differs')
    require(recipe['budgets'] == BUDGETS and recipe['maskSelectionPolicy'] in ('sse', 'tail_then_sse', 'frame_adaptive_v1'), 'Unreviewed budget/policy')
    if recipe['maskSelectionPolicy'] == 'frame_adaptive_v1':
        require(json.dumps(recipe.get('maskFrameAdaptivePolicy'), sort_keys=True, separators=(',', ':'))
                == json.dumps(engine.FRAME_ADAPTIVE_SETTINGS, sort_keys=True, separators=(',', ':')),
                'Exact recipe-bound versioned frame-adaptive policy required')
    require(recipe['maskSecondaryPolicy'] == 'raw_alpha_sse_then_original_alpha_weighted_ba_sse',
            'Explicit reviewed preservation tie policy required')
    selector = load_module(source_paths['block_select.py'], 'corpus_selector_bound')
    dependencies = selector.dependency_inventory()
    require(dependencies['inventorySHA256'] == recipe['dependencyInventorySHA256'], 'Actual decoder inventory differs')
    require({str(lexical(r['path'])): r['sha256'] for r in dependency_files}
            == {path: value['sha256'] for path, value in dependencies['files'].items()}, 'Declared decoder inventory incomplete')
    quality, settings, gate_sha = selector.load_quality(source_paths['quality.py'], named.get('maskPolicySource'))
    sys.modules['quality'] = quality  # pipeline's import is the same verified source module.
    pipeline = load_module(source_paths['pipeline.py'], 'corpus_pipeline_bound')
    codec = load_module(source_paths['block_codec.py'], 'corpus_codec_bound')
    codec_identity = original_codec_identity(source_paths['block_codec.py'], planner.CONTRACTS['codec'])
    require(gate_sha == recipe['gateSettingsSHA256'] == pipeline.GATE_SHA, 'Original gate settings changed')
    baseline = root / 'baseline/art'
    records = pipeline.baseline_records(baseline, named['baselineIndex'], sha(named['baselineIndex']))
    before.update({str(lexical(baseline / relative)): expected for relative, expected in records.items()})
    require({r['source'] for r in mapping['files']} == {r['path'] for r in read_json(named['assetCensus'])['assets']},
            'Mapped corpus differs from bound asset census')
    for row in mapping['files']:
        require(records.get(row['source']) == row['oldSHA256'], 'Original mapped source not captured')
        candidate = check(inside(root / recipe['candidateInput'], row['target']), row['newSHA256'])
        require(pipeline.dds_info(candidate) == row['dds'], 'Current candidate header differs')
        before[str(candidate)] = row['newSHA256']
    for job in plan['jobs']:
        for alias in job['aliases']:
            context = alias['context']
            check(inside(baseline, context['frameContext']['table']), context['frameContext']['tableSHA256'])
            if job['role'] == 'mask':
                check(inside(baseline, context['pairedOriginalColour']), context['pairedOriginalColourSHA256'])
    check(recipe['encoder']['path'], planner.CONTRACTS['official_encoder'])
    before[str(lexical(recipe['encoder']['path']))] = planner.CONTRACTS['official_encoder']
    require(recipe['encoder']['backend'] == 'gpu' and recipe['encoder']['adapterIndex'] == 0
            and recipe['encoder']['gpu'] and recipe['encoder']['driver'], 'Exact reviewed GPU identity required')
    require(type(recipe['maximumBlocksPerStage']) is int and 1 <= recipe['maximumBlocksPerStage'] <= 1048576
            and 0 < recipe['stageSeconds'] <= 3600, 'Bounded explicit repair resources required')
    final_frame_visits = sum(max(0, len((baseline / path).read_text(encoding='utf-8-sig').splitlines()) - 1)
                             for path in records if path.endswith('/frames.tsv'))
    final_frame_visits += sum(a['context']['frameContext']['rowCount'] for job in plan['jobs'] for a in job['aliases']
                              if a['context']['frameContext']['kind'] == 'standing')
    disk_plan = computed_disk_plan(plan['jobs'], mapping, records, baseline, recipe['maximumBlocksPerStage'], final_frame_visits)
    resource_module = None
    if resource_mode:
        resource_module = load_module(source_paths['corpus_resource.py'], 'corpus_resource_bound')
        allocation_api = resource_module.WindowsAllocation()
        allocation_unit = allocation_api.unit(output_root)
        resource_module.validate_policy(recipe['diskPolicy'], allocation_unit)
        require(recipe['diskPolicy']['temporaryBytes'] >= disk_plan['peakTemporaryBytes'],
                'Allocated-stage temporary reserve understates original bounded page work')
        resource_state = {'recipe': recipe, 'mapping': mapping, 'records': records,
                          'baseline': baseline, 'final_frame_visits': final_frame_visits}
        finalizer_bound = resource_phase_bounds('finalizer', resource_state)
        finalizer_upper = resource_module.upper_bound(finalizer_bound['logicalBytes'], finalizer_bound['fileSlots'],
            finalizer_bound['directorySlots'], allocation_unit, recipe['diskPolicy']['directoryEntryReserveBytes'])
        require(recipe['diskPolicy']['finalizerReserveBytes'] >= finalizer_upper['allocatedBytes'],
                'Explicit finalizer reserve understates unchanged complete gates')
        shared_bound = resource_phase_bounds('shared_tree', resource_state)
        shared_upper = resource_module.upper_bound(shared_bound['logicalBytes'], shared_bound['fileSlots'],
            shared_bound['directorySlots'], allocation_unit, recipe['diskPolicy']['directoryEntryReserveBytes'])
        disk_plan = {'schema': ('troop_dds_corpus_disk_plan/3' if batch_mode else 'troop_dds_corpus_disk_plan/2'),
                     'resourceMode': recipe['resourceMode'],
                     'worstCasePlan': disk_plan, 'sharedTreeUpperBound': shared_upper,
                     'finalizerUpperBound': finalizer_upper, 'policy': recipe['diskPolicy'],
                     'allocationUnitBytes': allocation_unit, 'completionWithinQuotaGuaranteed': False,
                     'compressionSavingsAssumed': False, 'hardlinkSavingsAssumed': False}
    fitter = FastFitter(recipe['fitter'], output / 'fit-batches', pipeline.process_memory, codec)
    fitter.maximum_batch_records = maximum_batch_records
    before.update(fitter.files)
    if args.execute:
        require(recipe.get('executionApproved') is True and recipe['fitter']['kind'] == 'reviewed_managed_fast_fitter',
                'Bulk execution needs explicit approval and reviewed fast fitter')
        if resource_mode:
            reserved = recipe['diskPolicy']['controlReserveBytes'] + recipe['diskPolicy']['finalizerReserveBytes']
            require(shared_upper['allocatedBytes'] + reserved <= recipe['diskPolicy']['maximumAdditionalBytes']
                    and allocation_api.free(output_root) >= shared_upper['allocatedBytes'] + reserved
                        + recipe['diskPolicy']['reserveBytes'], 'Initial allocated shared-tree lease cannot fit; no output permitted')
        else:
            complete_disk_gate(output_root, recipe['diskPolicy'], disk_plan)
    return locals()


def original_rgba(path, row, state):
    np, Image = state['selector'].np, state['selector'].Image
    check(path, row['oldSHA256'])
    with Image.open(path) as image:
        pixels = np.asarray(image.convert('RGBA')).copy()
    require(pixels.shape == (row['logicalHeight'], row['logicalWidth'], 4), 'Original logical pixels differ')
    padded = np.zeros((row['height'], row['width'], 4), dtype=np.uint8)
    padded[row['height'] - row['logicalHeight']:, :row['logicalWidth']] = pixels
    return pixels, padded


def context_entries(context, row, state):
    frame = context['frameContext']
    path = inside(state['baseline'], frame['table'])
    check(path, frame['tableSHA256'])
    if frame['kind'] == 'atlas':
        entries = state['selector'].frame_rows(path, frame['page'], row['logicalWidth'], row['logicalHeight'])
    else:
        entries, seen = [], set()
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if not line or line.startswith('#'):
                continue
            fields = line.split('\t')
            require(len(fields) == 8, 'Original standing columns differ')
            if fields[0] != frame['bank']:
                continue
            facing, x, y, w, h = map(int, fields[1:6])
            require(facing not in seen and 0 <= facing < 8 and min(x, y) >= 0 and min(w, h) > 0
                    and x + w <= row['logicalWidth'] and y + h <= row['logicalHeight']
                    and all(math.isfinite(float(v)) for v in fields[6:]), 'Invalid original standing frame')
            seen.add(facing)
            entries.append({'facing': facing, 'x': x, 'y': y, 'width': w, 'height': h})
        require(seen == set(range(8)), 'Complete standing facing coverage required')
    require(len(entries) == frame['rowCount'], 'Original context frame count differs')
    return entries


def prepare_white_pair_selection(selection, job, row, state, tree):
    """White-only fixed-normal comparison context; original fitter pixels are unchanged."""
    require(job['role'] == 'colour' and job['alias_roles'] == ['white-companion']
            and all(alias['role'] == 'white-companion' for alias in job['aliases']),
            'Fixed-normal paired selection is white-companion only')
    np = state['selector'].np
    top = row['height'] - row['logicalHeight']
    white = selection.original[top:, :row['logicalWidth']]
    contexts, targets, shared = [], [], {}
    for alias in job['aliases']:
        context, frame = alias['context'], alias['context']['frameContext']
        registry = frame['pageRegistryRow']
        require(frame['kind'] == 'standing' and len(registry) == 5 and registry[0] == frame['bank'],
                'White pair requires its authentic standing page registry row')
        parent = Path(context['source']).parent
        page_registry_path = inside(state['baseline'], (parent / 'standing-pages.tsv').as_posix())
        check(page_registry_path, frame['pageRegistrySHA256'])
        page_rows = [line.split('\t') for line in page_registry_path.read_text(encoding='utf-8-sig').splitlines()
                     if line and not line.startswith('#')]
        require(page_rows.count(registry) == 1, 'Standing page registry row differs from authentic normal/mask metadata')
        normal_name = (parent / registry[1]).as_posix()
        declared = frame['companionRows']
        matches = [pair for pair in declared if len(pair) == 5 and pair[0] == registry[2]
                   and (parent / pair[1].replace('\\', '/')).as_posix() == context['source']]
        require(len(matches) == 1, 'White companion registry relation is missing or ambiguous')
        companion = matches[0]
        require(companion[2] == context['oldSHA256'] == row['oldSHA256']
                and tuple(map(int, companion[3:5])) == (row['logicalWidth'], row['logicalHeight']),
                'White companion registry source/hash/dimensions differ')
        pair_registry_path = inside(state['baseline'], (parent / 'pairs.tsv').as_posix())
        check(pair_registry_path, frame['companionRegistrySHA256'])
        pair_rows = [line.split('\t') for line in pair_registry_path.read_text(encoding='utf-8-sig').splitlines()
                     if line and not line.startswith('#')]
        require(pair_rows.count(companion) == 1, 'White companion row differs from authentic pairs registry')
        require(normal_name in state['by_path'], 'White pair normal is absent from the bound initial mapping')
        normal = state['by_path'][normal_name]
        require(normal['source'] == normal_name and normal['oldSHA256'] == registry[2]
                and normal['role'] == 'colour' and normal['format'] == 'BC7_UNORM'
                and all(normal[k] == row[k] for k in ('width', 'height', 'logicalWidth', 'logicalHeight')),
                'White pair normal registry/layout identity differs')
        normal_path = inside(tree, normal['target'])
        check(normal_path, normal['newSHA256'])
        key = (normal['oldSHA256'], normal['newSHA256'])
        if key not in shared:
            original, unused = original_rgba(inside(state['baseline'], normal_name), normal, state)
            del unused
            decoded = state['pipeline'].logical_pixels(normal_path, normal)
            require(decoded.shape == original.shape == white.shape and decoded.dtype == np.uint8,
                    'White pair normal decoded layout differs')
            target = np.zeros(selection.original.shape[:2], dtype=np.int16)
            target[top:, :row['logicalWidth']] = (decoded[:, :, 3].astype(np.int16)
                - (original[:, :, 3].astype(np.int16) - white[:, :, 3].astype(np.int16)))
            shared[key] = (original, decoded, len(targets))
            targets.append(target)
        original, decoded, index = shared[key]
        check(inside(state['baseline'], normal_name), normal['oldSHA256'])
        check(normal_path, normal['newSHA256'])
        contexts.append({'alias': context['source'], 'normalOriginal': original, 'normalDecoded': decoded,
                         'normalPath': normal_path, 'normalSource': normal_name,
                         'normalOriginalSHA256': normal['oldSHA256'], 'normalDDS_SHA256': normal['newSHA256'],
                         'pageRegistryPath': page_registry_path, 'pageRegistrySHA256': frame['pageRegistrySHA256'],
                         'pairRegistryPath': pair_registry_path, 'pairRegistrySHA256': frame['companionRegistrySHA256'],
                         'proof': {'alias': context['source'], 'pageRegistryRow': registry,
                                   'companionRegistryRow': companion, 'pageRegistrySHA256': frame['pageRegistrySHA256'],
                                   'companionRegistrySHA256': frame['companionRegistrySHA256'],
                                   'normalSource': normal_name, 'normalOriginalSHA256': normal['oldSHA256'],
                                   'normalDDS': normal['target'], 'normalDDS_SHA256': normal['newSHA256'],
                                   'normalOriginalRGBASHA256': digest(original.tobytes()),
                                   'normalDecodedRGBASHA256': digest(decoded.tobytes()),
                                   'targetAlphaInt16SHA256': digest(targets[index].astype('<i2').tobytes())}})
    selection.white_pair_targets, selection.white_pair_contexts = targets, contexts


def white_pair_repair_blocks(selection, gate):
    """Only exact pair-MAX violating blocks; no whole-page/frame-SSE broadening."""
    require(gate['standalonePassed'] and gate['physicalHardHoles'] == 0,
            'White-only paired repair refuses unrelated standalone frame/hard-hole failures')
    np = selection.np
    invalid = np.zeros(selection.original.shape[:2], dtype=bool)
    for target in selection.white_pair_targets:
        invalid |= np.abs(selection.pixels[:, :, 3].astype(np.int16) - target) > 64
    blocks = invalid.reshape(selection.height // 4, 4, selection.width // 4, 4).any(axis=(1, 3))
    result = [(int(bx), int(by)) for by, bx in zip(*np.nonzero(blocks))]
    require(result or gate['whitePairPassed'],
            'White-only pair-MAE failure without pair-MAX targets is outside the finite repair scope')
    return sorted(result, key=lambda xy: (-xy[1], xy[0]))  # Exact native bottom-up row order.


def validate_selection(selection, aliases, row, state, tree, frame_path):
    """Every original alias frame, supplement and raw alpha; no fits inside gates."""
    np, quality, selector = state['selector'].np, state['quality'], state['selector']
    failed_regions, failures, count = [], [], 0
    white_contexts = getattr(selection, 'white_pair_contexts', None)
    pair_reports = []
    top_pad, lw, lh = row['height'] - row['logicalHeight'], row['logicalWidth'], row['logicalHeight']
    original, decoded = selection.original[top_pad:, :lw], selection.pixels[top_pad:, :lw]
    alpha_index_by_sha = state.get('alphaIndexByColourSHA', {})
    by_path = state['by_path']
    with (frame_path.open('x', encoding='utf-8') if frame_path is not None else io.StringIO()) as stream:
        for alias_number, alias in enumerate(aliases):
            context = alias['context']
            entries = context_entries(context, row, state)
            if selection.role == 'mask':
                paired = by_path[context['pairedOriginalColour']]
                a, _ = original_rgba(inside(state['baseline'], paired['source']), paired, state)
                b = state['pipeline'].logical_pixels(tree / paired['target'], paired)
            else:
                a, b = original, decoded
            for number, entry in enumerate(entries):
                x, y, w, h = (entry[k] for k in ('x', 'y', 'width', 'height'))
                top = lh - y - h
                rect = (slice(top, top + h), slice(x, x + w))
                report = quality.frame_report(a[rect], b[rect], original[rect] if selection.role == 'mask' else None,
                                              decoded[rect] if selection.role == 'mask' else None,
                                              palettes=number in (0, len(entries) // 2, len(entries) - 1))
                extra = selector.supplemental_failures(report) if selection.role == 'mask' else []
                report.update(alias=context['source'], contextNumber=alias_number, frame=entry, supplementalFailures=extra)
                encoded_report = json.dumps(report, separators=(',', ':'), allow_nan=False) + '\n'
                if state.get('resource_ledger') is not None:
                    require(len(encoded_report.encode('utf-8')) <= FRAME_ROW_MAXIMUM_BYTES,
                            'Frame report exceeds admitted unchanged-gate row bound; retain RED')
                stream.write(encoded_report)
                count += 1
                fields = sorted(set(report['failures'] + extra))
                if fields:
                    failures.append({'alias': context['source'], 'frame': entry, 'failures': fields})
                    # Colour failures in a mask context are dependencies, not mask contributors.
                    colour_failures = [f for f in fields if not f.startswith('mask:')]
                    if selection.role == 'mask' and colour_failures:
                        raise ValueError('Paired colour remains RED; mask fitting cannot repair its pixels')
                    region = {'rect': [x, top + top_pad, w, h], 'failures': fields}
                    if selection.role == 'mask':
                        region['alpha_context'] = alpha_index_by_sha[context['pairedOriginalColourSHA256']]
                        channels = report['maskVisibleWeighted']
                        region['tail_only'] = all(channels[name]['mae'] <= 3 for name in
                                                  ('redTeamTint', 'greenChop', 'blue', 'alpha'))
                    failed_regions.append(region)
            if white_contexts is not None:
                require(selection.role == 'colour' and len(white_contexts) == len(aliases),
                        'Complete white-only pair contexts required')
                pair = white_contexts[alias_number]
                require(pair['alias'] == context['source'], 'White paired alias order differs')
                check(inside(state['baseline'], pair['normalSource']), pair['normalOriginalSHA256'])
                check(pair['normalPath'], pair['normalDDS_SHA256'])
                check(pair['pageRegistryPath'], pair['pageRegistrySHA256'])
                check(pair['pairRegistryPath'], pair['pairRegistrySHA256'])
                paired = quality.paired_alpha_report(pair['normalOriginal'], original, pair['normalDecoded'], decoded)
                paired.update(alias=context['source'], normal=pair['normalSource'])
                pair_reports.append(paired)
            if selection.role == 'mask':
                del a, b
    raw = selector.raw_alpha_metrics(original, decoded, quality)
    raw_passed = selector.alpha_metrics_pass(raw)
    if selection.role == 'mask' and not raw_passed:
        failed_regions.append({'rect': [0, top_pad, lw, lh],
                               'failures': ['rawAlpha:' + k for v in raw.values() for k, limit in
                                            (('max', 64), ('mae', 2), ('p99', 24)) if v[k] > limit]})
    holes = int(np.count_nonzero(selection.choice < 0))
    gate = {'frameCount': count, 'failures': failures, 'failedFrameCount': len(failures),
            'rawAlpha': raw, 'maskRawAlphaPassed': raw_passed if selection.role == 'mask' else None,
            'physicalHardHoles': holes, 'passed': not failures and not holes and (selection.role != 'mask' or raw_passed)}
    if white_contexts is not None:
        gate.update(standalonePassed=gate['passed'], whitePairAlphaReports=pair_reports,
                    whitePairPassed=all(report['passed'] for report in pair_reports))
        gate['passed'] = gate['passed'] and gate['whitePairPassed']
    return gate, failed_regions


def archive_official(path, destination, planner):
    payload_sha, payload_bytes = sha(path), path.stat().st_size
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.write(path, 'payload.dds')
    return planner.verify_single_member_archive(destination, sha(destination), payload_sha, payload_bytes)


def tiny_decode(header, payload, state):
    tiny = bytearray(header)
    struct.pack_into('<III', tiny, 12, 4, 4, 16)
    with state['selector'].Image.open(io.BytesIO(bytes(tiny) + payload)) as image:
        return state['selector'].np.asarray(image.convert('RGBA')).copy()[::-1]



def frame_adaptive_search(original, alpha_contexts, official_loader, official_count,
                          owned_options, job, row, state, tree):
    """Bounded tested-grid/frame-prefix heuristic; unchanged gates decide PASS."""
    engine, np = state['engine'], state['selector'].np
    numerators = engine.FRAME_ADAPTIVE_SETTINGS['numerators']
    started = time.monotonic()
    seconds = state['recipe']['stageSeconds']
    require(type(seconds) is int and seconds > 0, 'Existing bounded stage allowance required')
    # Search is read-only: no per-pixel full inventory scans or unleased writes.
    # The ordinary enclosing frame/fit-close lease is observed at both ends.
    ledger = state.get('resource_ledger')
    if ledger is not None:
        ledger.check()
    def boundary():
        require(time.monotonic() - started <= seconds, 'Adaptive search time cap reached; retain RED')
    def finish(selection, summary):
        if ledger is not None:
            ledger.check()
        boundary()
        return selection, summary
    frames, rectangles, failure_indices = [], [], {}
    for alias_number, alias in enumerate(job['aliases']):
        context = alias['context']
        for entry in context_entries(context, row, state):
            key = json.dumps([context['source'], entry], sort_keys=True, separators=(',', ':'))
            failure_indices.setdefault(key, []).append(len(frames))
            frames.append((alias_number, context['source'], context.get('pairedOriginalColourSHA256'), entry))
            left, top = entry['x'], row['height'] - entry['y'] - entry['height']
            right, bottom = left + entry['width'], top + entry['height']
            rectangles.append((left // 4, top // 4, (right + 3) // 4, (bottom + 3) // 4))
    require(frames, 'All original alias/context frames required')
    def failed(gate):
        require(gate['frameCount'] == len(frames), 'Adaptive gate lost an original frame/context')
        indices = set()
        for failure in gate['failures']:
            key = json.dumps([failure['alias'], failure['frame']], sort_keys=True, separators=(',', ':'))
            require(key in failure_indices, 'Adaptive gate names an unknown alias/frame')
            indices.update(failure_indices[key])
        return indices
    grids, passes, summary = [], [], {'policy': 'frame_adaptive_v1', 'weightedGateCalls': 0,
                                     'adaptiveGateCalls': 0, 'passed': False, 'nativePageProof': False}
    for numerator in numerators:
        boundary()
        grid = engine.frame_adaptive_weighted_grid(original, alpha_contexts, official_loader,
            official_count, owned_options, np, numerator, boundary)
        if bool(np.any(grid < 0)):
            summary['stopReason'] = 'PHYSICAL_HOLES_REMAIN'
            return finish(None, summary)
        selection = engine.frame_adaptive_project(original, alpha_contexts, official_loader,
            official_count, owned_options, grid, np, boundary)
        gate, unused = validate_selection(selection, job['aliases'], row, state, tree, None)
        summary['weightedGateCalls'] += 1
        if gate['passed']:
            summary.update(passed=True, stopReason='WEIGHTED_WHOLE_GATE_PASS', numerator=numerator)
            return finish(selection, summary)
        bad = failed(gate)
        grids.append(grid)
        passes.append([number not in bad for number in range(len(frames))])
        del selection, unused
    frame_caps = []
    for number in range(len(frames)):
        safe = -1
        for index in range(len(numerators)):
            if not passes[index][number]:
                break
            safe = index
        if safe < 0:
            summary['stopReason'] = 'NO_TESTED_SAFE_FRAME_PREFIX'
            return finish(None, summary)
        frame_caps.append(safe)
    policy = engine.frame_adaptive_block_policy(frame_caps, rectangles, grids[0].shape, np)
    for candidate_number in range(engine.FRAME_ADAPTIVE_SETTINGS['maximumAdaptiveCandidates']):
        boundary()
        grid = np.empty(grids[0].shape, dtype=np.int32)
        for index, source_grid in enumerate(grids):
            use = policy == index
            grid[use] = source_grid[use]
        selection = engine.frame_adaptive_project(original, alpha_contexts, official_loader,
            official_count, owned_options, grid, np, boundary)
        gate, unused = validate_selection(selection, job['aliases'], row, state, tree, None)
        summary['adaptiveGateCalls'] += 1
        if gate['passed']:
            summary.update(passed=True, stopReason='ADAPTIVE_WHOLE_GATE_PASS', candidateIndex=candidate_number,
                           blockPolicySHA256=digest(policy.tobytes()))
            return finish(selection, summary)
        bad = failed(gate)
        del selection, unused
        if not bad:
            summary['stopReason'] = 'RAW_ALPHA_RED_WITH_ALL_FRAMES_PASS'
            return finish(None, summary)
        next_caps = list(frame_caps)
        for number in bad:
            next_caps[number] = max(0, next_caps[number] - 1)
        next_policy = engine.frame_adaptive_block_policy(next_caps, rectangles, policy.shape, np)
        if np.array_equal(next_policy, policy):
            summary['stopReason'] = 'NO_BLOCK_POLICY_CHANGE'
            return finish(None, summary)
        require(bool(np.all(next_policy <= policy)), 'Adaptive refinement increased a tested frame prefix')
        frame_caps, policy = next_caps, next_policy
    summary['stopReason'] = 'MAXIMUM_ADAPTIVE_CANDIDATES'
    return finish(None, summary)


def frame_adaptive_official_loader(selection, current, folder, row, state):
    """Reopen only exact verified current official archives, one page at a time."""
    provenance = [dict(option) for option in selection.options]
    require(len(provenance) in (6, 7), 'Complete current six officials and optional seed required')
    def load(index):
        require(type(index) is int and 0 <= index < len(provenance), 'Unknown official pool ordinal')
        option = provenance[index]
        if option['kind'] == 'bound_initial_official_candidate':
            check(current, option['sha256'])
            data = current.read_bytes()
            require(digest(data) == option['sha256'], 'Initial native official bytes changed')
        else:
            require(option['kind'] == 'official_whole_same_offset', 'Unreviewed official pool kind')
            path = folder / option['archive']
            state['planner'].verify_single_member_archive(path, option['archive_sha256'],
                option['payload_sha256'], option['payload_bytes'])
            with zipfile.ZipFile(path) as archive:
                data = archive.read('payload.dds')
            require(len(data) == option['payload_bytes'] and digest(data) == option['payload_sha256'],
                    'Loaded official native bytes changed')
        state['engine'].header_contract(data, row['width'], row['height'])
        with state['selector'].Image.open(io.BytesIO(data)) as image:
            decoded = state['selector'].np.asarray(image.convert('RGBA')).copy()[::-1]
        return data, decoded, option
    return load, len(provenance)


def repair_job(job, state, output, tree, fitter):
    engine, np, selector, pipeline = state['engine'], state['selector'].np, state['selector'], state['pipeline']
    rows = [state['by_path'][a['context']['source']] for a in job['aliases']]
    row = rows[0]
    admit_phase(state, 'job_setup_official', job)
    folder = output / 'jobs' / job['source_sha256']
    folder.mkdir(parents=True, exist_ok=False)
    original, padded = original_rgba(inside(state['baseline'], row['source']), row, state)
    source_pixel_sha = digest(original.tobytes())
    del original
    alpha_contexts, alpha_records, alpha_index = [], [], {}
    for alias in job['aliases']:
        context = alias['context']
        if job['role'] != 'mask' or context['pairedOriginalColourSHA256'] in alpha_index:
            continue
        paired = state['by_path'][context['pairedOriginalColour']]
        pixels, physical = original_rgba(inside(state['baseline'], paired['source']), paired, state)
        alpha_sha = digest(pixels[:, :, 3].tobytes())
        alpha_path = folder / ('alpha-' + context['pairedOriginalColourSHA256'] + '.bin')
        alpha_path.write_bytes(physical[:, :, 3].tobytes())
        alpha_index[context['pairedOriginalColourSHA256']] = len(alpha_contexts)
        alpha_contexts.append(np.memmap(alpha_path, mode='r', dtype=np.uint8, shape=(row['height'], row['width'])))
        alpha_records.append({'source': paired['source'], 'originalSHA256': paired['oldSHA256'],
                              'originalAlphaSHA256': alpha_sha, 'physicalAlphaSHA256': sha(alpha_path),
                              'cache': alpha_path.name})
        del pixels, physical
    # Repeated aliases still contribute their ORIGINAL context to joint ranking;
    # only fitting requests deduplicate equal measured 16-byte alpha blocks.
    if job['role'] == 'mask':
        alpha_contexts = [alpha_contexts[alpha_index[a['context']['pairedOriginalColourSHA256']]] for a in job['aliases']]
        state['alphaIndexByColourSHA'] = {}
        for number, alias in enumerate(job['aliases']):
            state['alphaIndexByColourSHA'].setdefault(alias['context']['pairedOriginalColourSHA256'], number)
    else:
        state['alphaIndexByColourSHA'] = {}
    adaptive = job['role'] == 'mask' and state['recipe']['maskSelectionPolicy'] == 'frame_adaptive_v1'
    selection = engine.Selection(padded, job['role'], np,
                                 'sse' if adaptive else state['recipe']['maskSelectionPolicy'])
    white_pair = job['role'] == 'colour' and job['alias_roles'] == ['white-companion']
    if white_pair:
        prepare_white_pair_selection(selection, job, row, state, tree)
    pool, header = [], None
    current = inside(state['root'] / state['recipe']['candidateInput'], row['target'])
    current_data = current.read_bytes()
    if struct.unpack_from('<I', current_data, 128)[0] == 98:
        header, _, _ = engine.header_contract(current_data, row['width'], row['height'])
        decoded = selector.decode(current)
        selection.add_official(current_data, decoded, alpha_contexts,
                               {'kind': 'bound_initial_official_candidate', 'path': str(current.relative_to(state['root'])),
                                'sha256': row['newSHA256'], 'mappingSHA256': sha(state['named']['mapping'])})
        del decoded
    if white_pair:
        require(header is not None and np.all(selection.choice >= 0),
                'White-only repair requires an intact hard-eligible bound initial BC7 base')
    del current_data
    input_png = folder / 'exact-physical-input.png'
    selector.Image.fromarray(padded).save(input_png, compress_level=1)
    # This private PNG contains the exact original pixels plus transparent top/right padding.
    with selector.Image.open(input_png) as check_image:
        require(np.array_equal(np.asarray(check_image.convert('RGBA')), padded), 'Private physical encoder input changed pixels')
    physical_input_sha = sha(input_png)
    for weight in state['planner'].OFFICIAL_ALPHA_WEIGHTS:
        disk_gate(output, state['recipe']['diskPolicy'], state['recipe']['diskPolicy']['temporaryBytes'])
        check(input_png, physical_input_sha)
        encoded, timing = pipeline.run_encoder(lexical(state['recipe']['encoder']['path']), input_png,
                                               folder / ('official-aw' + str(weight)), 'BC7_UNORM', 'gpu', weight)
        data = encoded.read_bytes()
        if state.get('resource_ledger') is not None:
            require((encoded.parent / 'encoder.log').stat().st_size <= 1024 ** 2,
                    'Official encoder log exceeds admitted ceiling; retain RED')
            state['resource_ledger'].check()
        actual_header, _, _ = engine.header_contract(data, row['width'], row['height'])
        require(header is None or actual_header == header, 'Official header changed across initial/weight options')
        header = actual_header
        decoded = selector.decode(encoded)
        archive_path = folder / ('official-aw' + str(weight) + '.zip')
        archived = archive_official(encoded, archive_path, state['planner'])
        if state.get('resource_ledger') is not None:
            state['resource_ledger'].checkpoint()
        provenance = {'kind': 'official_whole_same_offset', 'alphaWeight': weight, 'archive': archive_path.name,
                      **archived, 'encoder': state['recipe']['encoder'], 'timing': timing}
        pool.append(provenance)
        if white_pair:
            selection.options.append(dict(provenance))  # Genuine retained pool, not applied to this fixed base.
        else:
            selection.add_official(data, decoded, alpha_contexts, provenance)
        del data, decoded
        # Only this positively owned raw encoder output is removed after verified lossless archive closure.
        check(encoded, archived['payload_sha256'])
        encoded.unlink()
    check(input_png, physical_input_sha)
    settle_phase(state)
    cache_identity = {'job': job, 'sourceBindings': state['recipe']['sourceBindings'],
                      'fitter': fitter.identity, 'officialPool': pool, 'alphaContexts': alpha_records,
                      'gateSettingsSHA256': state['gate_sha'], 'dependencies': state['dependencies']['inventorySHA256']}
    cache = (None if state.get('resource_ledger') is not None
             else engine.OptionCache(folder / 'owned-options.sqlite', cache_identity))
    official_loader, official_count = (frame_adaptive_official_loader(selection, current, folder, row, state)
                                       if adaptive else (None, None))
    stages = []
    stage_error = None
    try:
        for stage_number in range(4):
            admit_phase(state, 'frame_gate', job, stage_number)
            gate, regions = validate_selection(selection, job['aliases'], row, state, tree,
                                               folder / ('stage-' + str(stage_number) + '-frames.jsonl'))
            gate_limit = (sum(a['context']['frameContext']['rowCount'] for a in job['aliases'])
                          * FRAME_ROW_MAXIMUM_BYTES + 65536 if state.get('resource_ledger') is not None else None)
            write_json(folder / ('stage-' + str(stage_number) + '-gates.json'), gate, gate_limit)
            stages.append({'stage': stage_number, 'gates': gate})
            if gate['passed'] or stage_number == 3 or (adaptive and stage_number == 1):
                settle_phase(state)
                break
            if adaptive and gate['physicalHardHoles'] == 0:
                candidate, summary = frame_adaptive_search(padded, alpha_contexts, official_loader,
                    official_count, [], job, row, state, tree)
                stages[-1]['officialAdaptiveSearch'] = summary
                if candidate is not None:
                    selection = candidate
                    settle_phase(state)
                    continue  # The next ordinary real-file gate must confirm this selection.
            settle_phase(state)
            if white_pair:
                blocks = white_pair_repair_blocks(selection, gate)
            else:
                blocks = (engine.frame_adaptive_targets(selection, regions, alpha_contexts,
                      state['recipe']['maximumBlocksPerStage']) if adaptive else
                      engine.residual_blocks(selection, regions, alpha_contexts, stage_number))
            if adaptive and not blocks:
                stages[-1]['adaptiveStopReason'] = 'NO_PHYSICAL_HOLE_OR_FAILED_RG_TARGETS'
                break
            if state.get('batch_mode'):
                begin_fit_scope(state, job, stage_number)
            else:
                admit_phase(state, 'fit', job, stage_number)
            if state.get('resource_ledger') is not None:
                state['resource_ledger'].open_mutable_cache(folder / 'owned-options.sqlite')
            if cache is None:
                cache = engine.OptionCache(folder / 'owned-options.sqlite', cache_identity,
                    state['recipe']['diskPolicy']['cacheMaximumBytes'],
                    state['resource_ledger'].guard_cache_write if state.get('batch_mode') else None)
            if state.get('batch_mode'):
                settle_phase(state)  #Constructor/identity writes are inside fit_stage_open.
            stages[-1]['fit'] = engine.fit_residual(selection, blocks, alpha_contexts, BUDGETS[stage_number],
                                                  fitter, state['codec'], cache, digest(json.dumps(job, sort_keys=True).encode()),
                                                  lambda payload: tiny_decode(header, payload, state),
                                                  state['recipe']['maximumBlocksPerStage'], state['recipe']['stageSeconds'],
                                                  **({'collect_only': True} if adaptive else {}))
            owned_options = stages[-1]['fit'].pop('collectedOptions') if adaptive else None
            if state.get('resource_ledger') is not None:
                if state.get('batch_mode'):
                    admit_phase(state, 'fit_stage_close', job, stage_number)
                cache.close()
                cache = None
                state['resource_ledger'].close_mutable_cache()
            if adaptive:
                candidate, summary = frame_adaptive_search(padded, alpha_contexts, official_loader,
                    official_count, owned_options, job, row, state, tree)
                stages[-1]['adaptiveSearch'] = summary
                if candidate is not None:
                    selection = candidate
                del owned_options
            settle_phase(state)
            if state.get('batch_mode'):
                state['resource_ledger'].end_fit_scope()
    except BaseException as error:
        stage_error = error
        raise
    finally:
        close_job_cache(state, cache, stage_error, job)
    passed = stages[-1]['gates']['passed']
    if not passed:
        write_json(folder / 'receipt.json', {'schema': 'troop_dds_corpus_page_red/1', 'passed': False,
                   'sourceSHA256': job['source_sha256'], 'role': job['role'], 'stages': stages,
                   'nativePayloadProof': False, 'publication': False})
        return None
    publication = (publication_selection_seal(selection.choice[::-1].astype('<i4').tobytes(), selection.options, job)
                   if state.get('batch_mode') else None)
    admit_phase(state, 'page_publish', job, publication=publication)
    if publication is not None:
        require(publication == publication_selection_seal(selection.choice[::-1].astype('<i4').tobytes(), selection.options, job),
                'Selected publication metadata changed after admission')
    data = selection.assembled(header)
    candidate = folder / 'repaired.dds'
    candidate.write_bytes(data)
    decoded = selector.decode(candidate)
    require(np.array_equal(decoded, selection.pixels), 'Actual assembled DDS does not match selected native block pixels')
    del decoded
    if publication is not None:
        require(publication == publication_selection_seal(selection.choice[::-1].astype('<i4').tobytes(), selection.options, job),
                'Selected publication metadata changed before grid/owned-row writes')
    selection.choice[::-1].astype('<i4').tofile(folder / 'native-choice-grid.bin')
    owned_rows_written = 0
    with (folder / 'owned-selected.jsonl').open('x', encoding='utf-8') as stream:
        for by, bx in zip(*np.nonzero(selection.choice >= 0)):
            option = selection.options[int(selection.choice[by, bx])]
            if option['kind'] != 'owned_mode4_5':
                continue
            encoded_option = json.dumps({'nativeByteOffset': engine.native_offset(int(bx), int(by), row['width'], row['height']),
                                         'payloadHex': bytes(selection.payloads[by, bx]).hex(), **option}, separators=(',', ':')) + '\n'
            if state.get('resource_ledger') is not None:
                require(len(encoded_option.encode('utf-8')) <= 16384 + 160 * len(job['aliases']),
                        'Owned option exceeds admitted all-alias provenance bound; retain RED')
            if publication is not None:
                require(owned_rows_written < publication['ownedSelectedBlockCount'],
                        'Publication owned row exceeds admitted count before write')
            stream.write(encoded_option)
            owned_rows_written += 1
    if publication is not None:
        require(owned_rows_written == publication['ownedSelectedBlockCount'], 'Publication owned row count differs')
    # Run all gates AGAIN against the actual independently decoded DDS bytes, not a virtual grid verdict.
    actual = selector.decode(candidate)
    selection.pixels = actual
    final_gate, _ = validate_selection(selection, job['aliases'], row, state, tree, folder / 'actual-native-frames.jsonl')
    require(final_gate['passed'], 'Actual assembled native DDS failed unchanged all-context gates')
    for alias in job['aliases']:
        context = alias['context']
        check(inside(state['baseline'], context['source']), context['oldSHA256'])
        check(inside(state['baseline'], context['frameContext']['table']), context['frameContext']['tableSHA256'])
        if job['role'] == 'mask':
            check(inside(state['baseline'], context['pairedOriginalColour']), context['pairedOriginalColourSHA256'])
    require(selector.dependency_inventory() == state['dependencies'], 'Per-page decoder/dependency drift')
    receipt = {'schema': ('troop_dds_corpus_native_page_proof/3' if state.get('batch_mode') else
                         'troop_dds_corpus_native_page_proof/2' if state.get('resource_ledger') is not None
                          else 'troop_dds_corpus_native_page_proof/1'),
               'producerScope': 'generic_corpus', 'sourceCommit': state['args'].source_commit,
               'DIAGNOSTIC_ONLY': False, 'nativePayloadProof': True, 'role': job['role'],
               'source': {'path': row['source'], 'sha256': row['oldSHA256'], 'pixelSHA256': source_pixel_sha,
                          'logicalWidth': row['logicalWidth'], 'logicalHeight': row['logicalHeight']},
               'aliases': job['aliases'], 'pairedOriginalAlphaContexts': alpha_records,
               'sourceBindings': state['recipe']['sourceBindings'], 'recipeSHA256': state['args'].recipe_sha256,
               'codecIdentity': state['codec_identity'],
               'officialPool': pool, 'selectedOptions': selection.options,
               'baseKind': 'official-selected',
               'base': {'archive': pool[0]['archive'], 'sha256': pool[0]['payload_sha256'], 'headerSHA256': digest(header)},
               'physicalEncoderInput': {'source': input_png.name, 'sha256': physical_input_sha,
                                        'exactOriginalPixelsPlusTransparentPadding': True},
               'nativeChoiceGrid': {'source': 'native-choice-grid.bin', 'sha256': sha(folder / 'native-choice-grid.bin')},
               'ownedSelectedBlocks': {'source': 'owned-selected.jsonl', 'sha256': sha(folder / 'owned-selected.jsonl')},
               'candidate': {'source': candidate.name, 'sha256': sha(candidate), 'headerSHA256': digest(header),
                             'decodedPixelSHA256': digest(actual.tobytes()), 'format': 'BC7_UNORM',
                             'headerUnchanged': True, 'allBlocksExactlySelected': True,
                             'changedSetExactlyListed': True},
               'sourceInputsBeforeAfterStable': True,
               'gateSettings': state['settings'], 'gateSettingsSHA256': state['gate_sha'],
               'gates': final_gate, 'stages': stages, 'dependencies': state['dependencies'], 'fitter': fitter.identity,
               'frameReport': {'source': 'actual-native-frames.jsonl', 'sha256': sha(folder / 'actual-native-frames.jsonl')},
               'passed': True, 'liveAcceptance': 'PENDING',
               'limits': 'Actual DDS software decode and all declared alias contexts; no Unity/GPU/shader/game execution.'}
    if white_pair:
        receipt['whitePairedAlphaPolicy'] = {
            'schema': 'troop_dds_white_fixed_normal_pair_selection/1', 'scope': 'white-companion-only',
            'pairAlphaMax': state['quality'].LIMITS['pairAlphaMax'],
            'pairAlphaMae': state['quality'].LIMITS['pairAlphaMae'], 'gateSettingsSHA256': state['gate_sha'],
            'fixedNormalContexts': [context['proof'] for context in selection.white_pair_contexts],
            'fixedNormalHashesCheckedBeforeAndAfter': True, 'originalFitterRGBAUnchanged': True,
            'selectionBase': 'bound_initial_official_candidate', 'officialPoolRetainedButNotApplied': True,
            'repairTargets': 'only blocks containing pair-MAX violating pixels',
            'candidateEligibility': 'all 16 pixels and every original pair context; existing colour hard gates retained',
            'pairInvalidCurrentMayYieldToWorseSourceSSE': True,
            'pairValidRanking': 'unchanged classification then black/white source SSE',
            'fullStandaloneFramesAndWholePagePairMAEMAXRechecked': True,
            'scopeLimits': 'Unrelated frame/hole and pair-MAE-only failures are refused; no normal reencoding.'}
    if state.get('resource_ledger') is not None:
        receipt['resourceMode'] = state['recipe']['resourceMode']
        receipt['resourceLeaseId'] = state['resource_ledger'].active['leaseId']
    if publication is not None:
        require(publication == publication_selection_seal(selection.choice[::-1].astype('<i4').tobytes(), selection.options, job)
                and sha(folder / 'native-choice-grid.bin') == publication['nativeChoiceGridSHA256'],
                'Selected publication metadata changed before proof write')
        receipt['publicationSelection'] = publication
    write_json(folder / 'receipt.json', receipt, resource_phase_bounds('page_publish', state, job, publication=publication)['logicalBytes']
               if state.get('resource_ledger') is not None else None)
    for alias_row in rows:
        target = lexical(tree / alias_row['target'])
        require(target.is_relative_to(tree), 'Candidate target escape')
        check(target, alias_row['newSHA256'])
        replace_private_link(tree, candidate, target, alias_row['newSHA256'], state['recipe']['treeMode'])
        alias_row.update(newSHA256=receipt['candidate']['sha256'], format='BC7_UNORM', dds=pipeline.dds_info(target),
                         payloadBytes=row['width'] * row['height'],
                         corpusRepair={'proof': (folder / 'receipt.json').relative_to(output).as_posix(),
                                       'proofSHA256': sha(folder / 'receipt.json'), 'sourceSHA256': row['oldSHA256']})
        alias_row['priorEncoderTiming'] = alias_row['encoderTiming']
        alias_row['encoderTiming'] = {'backend': 'native-block-composition',
                                     'settings': {'format': 'BC7_UNORM', 'straightAlpha': True, 'mipLevels': 1,
                                                  'compositionProofSHA256': sha(folder / 'receipt.json')}}
        alias_row['quality'] = pipeline.validate_page(state['baseline'] / alias_row['source'], target, alias_row['role'])
    settle_phase(state)
    return receipt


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


def _canonical_final_supplemental_gate(state, output, tree, mapping):
    """Authenticated current R/G acceptance; unread B/A stay measured diagnostics."""
    selector, pipeline = state['selector'], state['pipeline']
    require(mapping.get('schema') == 'troop_dds_conversion/1' and mapping.get('complete') is True
            and mapping['files'] == state['mapping']['files'], 'Actual complete final mapping required')
    binding = {'policy': mapping['maskPolicy'], 'policySource': mapping['maskPolicySource'], 'shaderProof': mapping['maskShaderProof']}
    pipeline.require_policy(binding)
    require(mapping['encoderEnvironment']['maskPolicy'] == binding and pipeline.shader_policy(binding['shaderProof']['path']) == binding,
            'Current mask policy/source/shader binding differs')
    masks = [row for row in mapping['files'] if row['role'] == 'mask']
    for row in masks:
        pipeline.require_encoding(row, binding)
        require(row.get('corpusRepair') is None and row.get('codecException') is None, 'Canonical masks cannot inherit legacy repair acceptance')
    visits, failures, legacy_ba = 0, [], 0
    for name in ('frame-quality.jsonl', 'standing-frame-quality.jsonl'):
        require((output / name).is_file(), 'Final complete frame report missing')
        with (output / name).open('r', encoding='utf-8') as stream:
            for line in stream:
                row = parse(line)
                require(row['passed'] is True and row['failures'] == [], 'Original final frame gate is RED')
                require(row.get('maskPolicySchema') == binding['policy']['schema'] and row.get('maskUnreadChannelsDiagnosticOnly') == ['blue', 'alpha'], 'Current frame mask boundary missing')
                area = row['alpha']['samples']; require(type(area) is int and area > 0, 'Original frame sample area missing')
                _mask_diagnostic_metric(row['alpha'], area)
                require(type(row.get('maskVisibleWeighted')) is dict and set(row['maskVisibleWeighted']) == {'redTeamTint', 'greenChop', 'blue', 'alpha'}, 'Exact four mask channels required')
                cutoffs = row.get('sevenCutoffAlphaCPU')
                require(type(cutoffs) is dict and set(cutoffs) == {str(value) for value in state['quality'].CUTOFFS}, 'Complete seven-cutoff diagnostic domain required')
                require(all(_mask_diagnostic_metric(value, area)['samples'] == area for value in cutoffs.values()), 'Seven-cutoff diagnostics must cover the full frame area')
                channels = {k: _mask_diagnostic_metric(row['maskVisibleWeighted'][k], area) for k in ('redTeamTint', 'greenChop', 'blue', 'alpha')}
                require(len({v['samples'] for v in channels.values()}) == 1, 'Mask visible sample coverage differs')
                extra = ['mask:' + k for k in ('redTeamTint', 'greenChop') if channels[k]['mae'] > 3 or channels[k]['p99'] > 24]
                legacy_ba += bool(selector.supplemental_failures(row)); visits += 1
                if extra: failures.append({'report': name, 'frame': visits, 'failures': extra})
    groups, legacy_alpha = {}, 0
    with (output / 'final-mask-raw-alpha.jsonl').open('x', encoding='utf-8') as stream:
        for row in masks:
            key = (row['oldSHA256'], row['newSHA256'])
            if key in groups: continue
            check(tree / row['target'], row['newSHA256'])
            measured = pipeline.validate_page(state['baseline'] / row['source'], tree / row['target'], 'mask')
            area = row['logicalWidth'] * row['logicalHeight']
            alpha = {scope: _mask_diagnostic_metric(measured[scope][3], area) for scope in ('allPixels', 'nonzeroSourcePixels')}
            require(alpha['allPixels']['samples'] == area, 'Actual logical mask sample coverage differs')
            legacy_passed = selector.alpha_metrics_pass(alpha); legacy_alpha += not legacy_passed
            groups[key] = {'source': row['source'], 'sourceSHA256': row['oldSHA256'], 'candidateSHA256': row['newSHA256'],
                           'rawAlpha': alpha, 'legacyRawAlphaPassed': legacy_passed, 'rawAlphaDiagnosticOnly': True}
            stream.write(json.dumps(groups[key], separators=(',', ':')) + '\n')
    receipt = {'schema': 'troop_dds_corpus_supplemental_gate/2', 'passed': not failures, 'frameVisits': visits,
        'uniqueActualMaskDecodes': len(groups), 'failures': failures,
        'maskRawAlphaReportSHA256': sha(output / 'final-mask-raw-alpha.jsonl'),
        'frameReports': {name: sha(output / name) for name in ('frame-quality.jsonl', 'standing-frame-quality.jsonl')},
        'gateSettingsSHA256': state['gate_sha'], 'liveAcceptance': 'PENDING', **binding,
        'unreadChannelsDiagnosticOnly': ['blue', 'alpha'], 'rawMaskAlphaDiagnosticOnly': True,
        'thresholds': {'visibleWeightedRG': {'mae': 3.0, 'p99': 24}},
        'legacyDiagnostics': {'blueAlphaFailedFrameVisits': legacy_ba, 'rawAlphaFailedSourceGroups': legacy_alpha}}
    write_json(output / 'SUPPLEMENTAL_RECEIPT.json', receipt)
    require(receipt['passed'], 'Final current-policy R/G supplemental gate is RED')
    return receipt


def final_supplemental_gate(state, output, tree, final_mapping=None):
    if final_mapping is not None and any(k in final_mapping for k in ('maskPolicy', 'maskPolicySource', 'maskShaderProof')):
        return _canonical_final_supplemental_gate(state, output, tree, final_mapping)
    """Fresh final corpus B/A frame metrics and actual logical mask-alpha decode."""
    selector, pipeline = state['selector'], state['pipeline']
    frame_count, failures = 0, []
    for name in ('frame-quality.jsonl', 'standing-frame-quality.jsonl'):
        path = output / name
        require(path.is_file(), 'Final complete frame report missing')
        with path.open('r', encoding='utf-8') as stream:
            for line in stream:
                row = parse(line)
                require(row['passed'] is True and row['failures'] == [], 'Original final frame gate is RED')
                extra = selector.supplemental_failures(row)
                frame_count += 1
                if extra:
                    failures.append({'report': name, 'frame': frame_count, 'failures': extra})
    raw_groups = {}
    with (output / 'final-mask-raw-alpha.jsonl').open('x', encoding='utf-8') as stream:
        for row in state['mapping']['files']:
            if row['role'] != 'mask':
                continue
            key = (row['oldSHA256'], row['newSHA256'])
            if key in raw_groups:
                continue
            check(tree / row['target'], row['newSHA256'])
            measured = pipeline.validate_page(state['baseline'] / row['source'], tree / row['target'], 'mask')
            alpha = {scope: measured[scope][3] for scope in ('allPixels', 'nonzeroSourcePixels')}
            passed = selector.alpha_metrics_pass(alpha)
            raw_groups[key] = {'source': row['source'], 'sourceSHA256': row['oldSHA256'],
                               'candidateSHA256': row['newSHA256'], 'rawAlpha': alpha, 'passed': passed}
            stream.write(json.dumps(raw_groups[key], separators=(',', ':')) + '\n')
            if not passed:
                failures.append({'source': row['source'], 'scope': 'raw-mask-logical-alpha'})
    receipt = {'schema': 'troop_dds_corpus_supplemental_gate/1', 'passed': not failures,
               'frameVisits': frame_count, 'uniqueActualMaskDecodes': len(raw_groups), 'failures': failures,
               'maskRawAlphaReportSHA256': sha(output / 'final-mask-raw-alpha.jsonl'),
               'frameReports': {name: sha(output / name) for name in ('frame-quality.jsonl', 'standing-frame-quality.jsonl')},
               'gateSettingsSHA256': state['gate_sha'], 'liveAcceptance': 'PENDING'}
    write_json(output / 'SUPPLEMENTAL_RECEIPT.json', receipt)
    require(receipt['passed'], 'Final corpus supplementary B/A or mask raw alpha is RED')
    return receipt


def run(args):
    state = preflight(args)
    state['args'] = args
    if not args.execute:
        print(json.dumps({'schema': 'troop_dds_corpus_repair_preflight/1', 'passed': True,
                          'counts': state['plan']['counts'], 'diskPlan': state['disk_plan'],
                          'outputCreated': False, 'pixelDecoding': False}))
        return 0
    output = state['output']
    output.mkdir(parents=True, exist_ok=False)
    fitter = state['fitter']
    state['resource_ledger'] = None
    receipts, red = [], []
    try:
        if state['resource_mode']:
            resource = state['resource_module']
            state['resource_ledger'] = (resource.BatchLedger if state.get('batch_mode') else resource.Ledger)(output, state['recipe']['diskPolicy'],
                {'sourceCommit': args.source_commit, 'recipeSHA256': args.recipe_sha256,
                 'sourceBindingsSHA256': resource.binding_hash(state['recipe']['sourceBindings']),
                 'fitterBindingSHA256': resource.binding_hash(fitter.identity)}, state['allocation_api'])
            fitter.resource_ledger, fitter.resource_module = state['resource_ledger'], resource
            fitter.resource_state = state
        admit_phase(state, 'shared_tree')
        write_json(output / 'DISK_PLAN.json', state['disk_plan'])
        write_json(output / 'INPUT_BINDINGS_BEFORE.json', state['before'],
                   state['recipe']['diskPolicy']['controlReserveBytes'] // 4 if state['resource_mode'] else None)
        tree = output / 'art'
        tree.mkdir()
        state['by_path'] = {row['source']: row for row in state['mapping']['files']}
        #There is exactly one private tree; the explicit resource mode always copies it.
        converted = set(state['by_path'])
        for relative, fingerprint in state['records'].items():
            if relative in converted:
                continue
            path = lexical(tree / relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            stage_file(inside(state['baseline'], relative), path, fingerprint, state['recipe']['treeMode'])
        for row in state['mapping']['files']:
            path = lexical(tree / row['target'])
            path.parent.mkdir(parents=True, exist_ok=True)
            stage_file(inside(state['root'] / state['recipe']['candidateInput'], row['target']), path,
                       row['newSHA256'], state['recipe']['treeMode'])
        settle_phase(state)
        for job in state['plan']['jobs']:
            disk_gate(output, state['recipe']['diskPolicy'], state['recipe']['diskPolicy']['temporaryBytes'])
            receipt = repair_job(job, state, output, tree, fitter)
            if receipt is None:
                red.append(job['source_sha256'])
            else:
                receipts.append(receipt['candidate']['sha256'])
            # Snapshot remains incomplete until the entire finalizer passes; checkpoint is fresh each time.
            admit_phase(state, 'checkpoint')
            write_json(output / ('mapping-checkpoint-' + str(len(receipts) + len(red)).zfill(4) + '.json'),
                       {**state['mapping'], 'complete': False, 'corpusRepairRedSources': red},
                       resource_phase_bounds('checkpoint', state)['logicalBytes'] if state['resource_mode'] else None)
            settle_phase(state)
        require(not red, 'Corpus has RED source cohorts; complete mapping refused')
        admit_phase(state, 'finalizer')
        groups = {}
        for row in state['mapping']['files']:
            prior = groups.setdefault(row['oldSHA256'], row['newSHA256'])
            require(prior == row['newSHA256'], 'Shared original-source DDS identity diverged')
        # Metadata will be regenerated: first unlink only private links to metadata inode inputs.
        audit = read_json(state['named']['registryAudit'])
        metadata = {r['path']: r['sha256'] for key in ('manifests', 'hashInventories') for r in audit[key]}
        metadata.update({r['path']: r['sha256'] for r in audit['heraldryRegistries'] if Path(r['path']).name != 'standing-frames.tsv'})
        require(len(metadata) == 168, 'Metadata finalization scope differs')
        for relative in metadata:
            target = lexical(tree / relative)
            check(target, metadata[relative])
            target.unlink()
        frames = {}
        for relative in state['records']:
            if relative.endswith('/frames.tsv'):
                bank = relative.rsplit('/', 1)[0]
                pages = {int(Path(r['source']).stem.removeprefix('page')): (r['logicalWidth'], r['logicalHeight'])
                         for r in state['mapping']['files'] if r['source'].rsplit('/', 1)[0] == bank and r['role'] == 'colour'}
                if pages:
                    frames[bank] = state['pipeline'].validate_frames(state['baseline'] / relative, pages)
        scope = {'metadata': metadata, 'censusSha256': sha(state['named']['assetCensus']),
                 'auditSha256': sha(state['named']['registryAudit']), 'baselineIndexSha256': sha(state['named']['baselineIndex'])}
        environment = {'corpusRepairRecipeSHA256': args.recipe_sha256}
        if state['plan']['jobs'] and all(job['alias_roles'] == ['white-companion'] for job in state['plan']['jobs']):
            environment = copy.deepcopy(state['mapping']['encoderEnvironment'])
            require(isinstance(environment, dict) and 'maskPolicy' in environment
                    and environment.get('colourCache') == state['mapping'].get('colourCache'),
                    'White-only finalization requires truthful initial mask policy and exact independent colour-cache binding')
            environment['corpusRepairRecipeSHA256'] = args.recipe_sha256
        result = state['pipeline'].finish(state['baseline'], output, None, 'gpu', 32, state['records'],
                                           state['recipe']['encoder'], state['mapping']['files'], scope,
                                           environment, len(groups), frames)
        require(result['complete'] is True, 'Final mapping not complete')
        supplemental = final_supplemental_gate(state, output, tree, result)
        fitter.boundary(complete=True)
        for path, expected in state['before'].items():
            check(path, expected)
        require(state['selector'].dependency_inventory() == state['dependencies'], 'Decoder/dependency drift')
        write_json(output / 'INPUT_BINDINGS_AFTER.json', {path: sha(path) for path in state['before']},
                   state['recipe']['diskPolicy']['controlReserveBytes'] // 4 if state['resource_mode'] else None)
        settle_phase(state)
        ledger_binding = state['resource_ledger'].finish(True) if state['resource_mode'] else None
        corpus_receipt = {'schema': ('troop_dds_corpus_repair_receipt/3' if state.get('batch_mode') else
                                   'troop_dds_corpus_repair_receipt/2' if state['resource_mode']
                                     else 'troop_dds_corpus_repair_receipt/1'),
                   'passed': True, 'mappingSHA256': sha(output / 'mapping.json'), 'sourceCommit': args.source_commit,
                   'recipeSHA256': args.recipe_sha256, 'counts': state['plan']['counts'],
                   'sharedSourceIdentityGroups': len(groups), 'allInputBindingsUnchanged': True,
                   'supplementalReceiptSHA256': sha(output / 'SUPPLEMENTAL_RECEIPT.json'),
                   'inputBindingsBeforeSHA256': sha(output / 'INPUT_BINDINGS_BEFORE.json'),
                   'inputBindingsAfterSHA256': sha(output / 'INPUT_BINDINGS_AFTER.json'),
                   'liveAcceptance': 'PENDING'}
        if ledger_binding is not None:
            corpus_receipt.update(resourceMode=state['recipe']['resourceMode'], resourceLedger=ledger_binding)
        write_json(output / 'CORPUS_RECEIPT.json', corpus_receipt, 1024 ** 2 if state['resource_mode'] else None)
        return 0
    except Exception as error:
        # Preserve an intermediate mapping as explicitly unapproved evidence on any later gate/closure failure.
        mapping_path, unapproved = lexical(output / 'mapping.json'), lexical(output / 'UNAPPROVED_MAPPING.json')
        if mapping_path.is_file():
            require(not unapproved.exists() and mapping_path.is_relative_to(output) and unapproved.is_relative_to(output),
                    'Unexpected failed-mapping retention hazard')
            mapping_path.rename(unapproved)
        ledger_binding, ledger_error = None, None
        if state['resource_mode'] and state['resource_ledger'] is None:
            ledger_error = 'Ledger construction did not complete; partial evidence retained'
        elif state['resource_mode'] and not state['resource_ledger'].closed:
            try:
                ledger_binding = state['resource_ledger'].finish(False)
            except Exception as close_error:
                ledger_error = str(close_error)
        write_json(output / 'CORPUS_RED.json', {'schema': 'troop_dds_corpus_repair_red/1', 'passed': False,
                   'error': str(error), 'sourceCommit': args.source_commit, 'recipeSHA256': args.recipe_sha256,
                   'completedJobs': len(receipts), 'redSources': red, 'completeMappingApproved': False,
                   **({'resourceMode': state['recipe']['resourceMode'], 'resourceLedger': ledger_binding,
                       'resourceLedgerCloseError': ledger_error,
                       'resourceCleanupErrors': state.get('resource_cleanup_errors', [])} if state['resource_mode'] else {})},
                   1024 ** 2 if state['resource_mode'] else None)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'recipe', 'source-dir', 'out'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--recipe-sha256', required=True)
    parser.add_argument('--source-commit', required=True)
    parser.add_argument('--execute', action='store_true')
    return run(parser.parse_args())


if __name__ == '__main__':
    raise SystemExit(main())
