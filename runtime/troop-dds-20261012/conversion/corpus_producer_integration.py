"""Bounded saved-request throughput replay; actual fits require explicit reviewed GO.

No original page decode, DDS assembly, corpus trial, canonical or game writes.
The historical manufactured adapter control remains explicitly gated.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import copy
import importlib.util
import json
import hashlib
import os
import sqlite3
import stat
import types
import ctypes
import io
import struct
from pathlib import Path
import time
import contextlib

AUDIT_SHA = '832c9ef359a5828e7fd0f585b1b1388741c3a44989d53468b54288fadf7f6c41'
OLD_ENGINE_SHA = 'c2045936af83f8977625b5e8eb6bba7501b41f43c2c8c383e29873f9414b352b'
CODEC_SHA = 'e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f'
SOURCE_FILES = ('corpus_producer_integration.py', 'corpus_engine.py', 'corpus_producer.py',
                'block_codec.py', 'block_select.py', 'pipeline.py', 'quality.py')


def safe(path):
    path = Path(path)
    if '..' in path.parts:
        raise ValueError('Raw traversal refused')
    path = Path(os.path.abspath(path))
    for item in (*reversed(path.parents), path):
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Reparse/symlink ancestry refused')
    return path


def hash_file(path):
    with safe(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def captured_module(path, data, name):
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def capture_sources(old_dir=None):
    paths = [Path(__file__).with_name(name) for name in SOURCE_FILES]
    if old_dir:
        paths += [safe(old_dir) / name for name in ('corpus_engine.py', 'corpus_producer.py')]
    result = {}
    for path in paths:
        path = safe(path)
        data = path.read_bytes()
        result[str(path)] = {'bytes': data, 'sha256': hashlib.sha256(data).hexdigest()}
    return result


def decoder_files_before_import():
    # Discover file trees without importing NumPy/Pillow or executing their source.
    roots = {}
    for name in ('numpy', 'PIL'):
        found = [safe(Path(root) / name) for root in sys.path if root and (Path(root) / name / '__init__.py').is_file()]
        if not found:
            raise ValueError('Decoder package absent: ' + name)
        roots[name] = found[0]
    for name in ('numpy.libs', 'pillow.libs'):
        path = roots['numpy'].parent / name
        if path.exists():
            roots[name] = safe(path)
    paths = [safe(path) for root in roots.values() for path in root.rglob('*')
             if path.is_file() and path.suffix.lower() in ('.py', '.pyc', '.pyd', '.dll')]
    paths += [safe(sys.executable)]
    dll = Path(sys.base_prefix) / ('python' + str(sys.version_info.major) + str(sys.version_info.minor) + '.dll')
    if dll.exists():
        paths.append(safe(dll))
    return {str(path): hash_file(path) for path in paths}


def bootstrap(captured, deps):
    global engine, producer
    root = Path(__file__).parent
    def load(name, alias):
        path = safe(root / name)
        return captured_module(path, captured[str(path)]['bytes'], alias)
    # Every owned source and complete decoder tree was captured/hashed first.
    engine = load('corpus_engine.py', 'throughput_current_engine')
    producer = load('corpus_producer.py', 'throughput_current_producer')
    codec = load('block_codec.py', 'throughput_frozen_codec')
    producer.require(hashlib.sha256(captured[str(safe(root / 'block_codec.py'))]['bytes'].replace(b'\r\n', b'\n')).hexdigest() == CODEC_SHA,
                     'Frozen codec changed')
    selector = load('block_select.py', 'throughput_selector')
    actual = selector.dependency_inventory()
    producer.require({path: row['sha256'] for path, row in actual['files'].items()} == deps,
                     'Imported decoder tree differs from pre-import capture')
    quality = load('quality.py', 'quality')
    pipeline = load('pipeline.py', 'throughput_pipeline')
    return codec, selector, pipeline


def run(args):
    build_path = producer.check(args.build_receipt, args.build_receipt_sha256)
    build = producer.read_json(build_path)
    output = producer.lexical(args.out)
    namespace = producer.lexical(Path(__file__).parents[3] / '_work/bc7-dds-20261012/conversion/corpus-producer-controls')
    producer.require(output.is_relative_to(namespace) and output != namespace and not output.exists(), 'Fresh private control output required')
    sources = {str(path): producer.sha(path) for path in Path(__file__).parent.iterdir()
               if path.name in ('corpus_engine.py', 'corpus_producer.py', 'corpus_producer_checks.py',
                                'corpus_producer_integration.py', 'block_codec.py', 'block_select.py', 'pipeline.py', 'quality.py')}
    for name in ('block_codec.py', 'block_select.py', 'pipeline.py', 'quality.py'):
        producer.require(str(Path(__file__).with_name(name)) in sources, 'Control source inventory incomplete')
    codec = _codec
    producer.original_codec_identity(Path(__file__).with_name('block_codec.py'),
                                    'e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f')
    selector = _selector
    dependencies = selector.dependency_inventory()
    pipeline = _pipeline
    dotnet = [path for path in build['toolchainBefore'] if Path(path).name.casefold() == 'dotnet.exe']
    producer.require(len(dotnet) == 1, 'Actual build has ambiguous dotnet host')
    binding = {'kind': 'reviewed_managed_fast_fitter', 'worker': build['binary'], 'dotnet': dotnet[0],
               'binarySHA256': build['binarySHA256'], 'runtimeVersion': '9.0.13',
               'buildReceipt': str(build_path), 'buildReceiptSHA256': args.build_receipt_sha256}
    # ALL sources/toolchain/artifacts are read and hashed before the first control output write.
    fitter = producer.FastFitter(binding, output / 'batches', pipeline.process_memory, codec)
    np = codec.np
    requests = []
    for index in range(256):
        role = 'colour' if index % 2 == 0 else 'mask'
        source = np.empty((4, 4, 4), dtype=np.uint8)
        for y in range(4):
            for x in range(4):
                source[y, x] = [(index + 11 * x + 17 * y) % 256, (7 * index + x + 5 * y) % 256,
                                (13 * x + 3 * y) % 256, (19 * index + 23 * x + 37 * y) % 256]
        alpha = np.asarray([(index + 29 * i) % 256 for i in range(16)], dtype=np.uint8).reshape(4, 4)
        requests.append({'id': 'manufactured-' + str(index).zfill(3), 'role': role,
                         'originalRGBANativeHex': source.tobytes().hex(),
                         'pairedOriginalAlphaNativeHex': alpha.tobytes().hex() if role == 'mask' else None,
                         'budget': producer.BUDGETS[0]})
    output.mkdir(parents=True, exist_ok=False)
    before = {**sources, **fitter.files}
    producer.write_json(output / 'ALL_INPUTS_BEFORE.json', before)
    start = time.monotonic()
    try:
        first = engine.response_contract(requests, fitter.fit_batch(requests))
        second = engine.response_contract(requests, fitter.fit_batch(requests))
        producer.require([r['options'] for r in first] == [r['options'] for r in second], 'Actual fresh-process candidate determinism failed')
        checks = 0
        import struct
        import io
        header = bytearray(148)
        header[:4] = b'DDS '
        for offset, value in ((4, 124), (8, 0x81007), (12, 4), (16, 4), (20, 16), (24, 1),
                              (76, 32), (80, 4), (108, 0x1000), (128, 98), (132, 3), (140, 1), (144, 1)):
            struct.pack_into('<I', header, offset, value)
        header[84:88] = b'DX10'
        for row in first:
            for option in row['options']:
                body = bytes.fromhex(option['payloadHex'])
                with selector.Image.open(io.BytesIO(bytes(header) + body)) as image:
                    decoded = np.asarray(image.convert('RGBA')).copy()
                producer.require(np.array_equal(decoded, codec.decode(body)), 'Actual fitter independent tiny Pillow parity failed')
                checks += 1
        # Real-output corruption refusals, not invented worker fields.
        raw_path = output / 'batches/batch-000000/output.jsonl'
        raw_rows = [producer.parse(line) for line in raw_path.read_text(encoding='utf-8').splitlines()]
        input_sha = producer.sha(output / 'batches/batch-000000/input.jsonl')
        mutations = [raw_rows[:-1], copy.deepcopy(raw_rows), copy.deepcopy(raw_rows), copy.deepcopy(raw_rows)]
        mutations[1][0]['binarySHA256'] = '0' * 64
        mutations[2][0]['jitPolicy'] = '1'
        mutations[3][-1]['binarySHA256'] = '0' * 64
        for rows in mutations:
            try:
                producer.fast_result_contract(requests, rows, input_sha, binding['binarySHA256'], binding['runtimeVersion'], codec)
            except (ValueError, KeyError):
                checks += 1
            else:
                raise ValueError('Actual worker footer/binary/JIT corruption was accepted')
        fitter.boundary(complete=True)
        for path, expected in before.items():
            producer.check(path, expected)
        producer.require(selector.dependency_inventory() == dependencies, 'Control decoder dependency churn')
        after = {path: producer.sha(path) for path in before}
        producer.write_json(output / 'ALL_INPUTS_AFTER.json', after)
        receipt = {'schema': 'troop_dds_corpus_actual_fitter_adapter_controls/1', 'passed': True,
                   'manufacturedRecordsPerBatch': 256, 'freshProcesses': 2, 'checks': checks,
                   'candidateContentDeterministic': True, 'binarySHA256': binding['binarySHA256'],
                   'buildReceiptSHA256': args.build_receipt_sha256, 'allInputsReadBeforeFirstWrite': True,
                   'allInputsBeforeAfterStable': before == after, 'decoderDependencies': dependencies,
                   'elapsedSecondsIncludingClosure': time.monotonic() - start,
                   'inputInventoryBeforeSHA256': producer.sha(output / 'ALL_INPUTS_BEFORE.json'),
                   'inputInventoryAfterSHA256': producer.sha(output / 'ALL_INPUTS_AFTER.json'),
                   'realTroopPagesRead': False, 'gpuEncoderInvoked': False, 'realPageDDSAssembled': False,
                   'fullPageOrCorpusQuality': 'UNMEASURED'}
        producer.write_json(output / 'receipt.json', receipt)
        print(json.dumps({k: receipt[k] for k in ('passed', 'manufacturedRecordsPerBatch', 'freshProcesses', 'checks', 'elapsedSecondsIncludingClosure')}))
        return 0
    except Exception as error:
        producer.write_json(output / 'RED.json', {'passed': False, 'error': str(error), 'actualWorkerProtocolPassed': False,
                                                'realTroopPagesRead': False, 'gpuEncoderInvoked': False})
        raise


@contextlib.contextmanager
def read_locks(paths):
    handles = []
    try:
        if os.name == 'nt':
            from ctypes import wintypes
            create = ctypes.windll.kernel32.CreateFileW
            create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                               wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
            create.restype = wintypes.HANDLE
            for path in paths:
                handle = create(str(path), 0x80000000, 1, None, 3, 0x80, None)
                if handle == ctypes.c_void_p(-1).value:
                    raise OSError('Cannot acquire immutable read sharing: ' + str(path))
                handles.append(handle)
        yield
    finally:
        for handle in reversed(handles):
            ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(handle))


def native_request(row, budget):
    return {'id': row['id'], 'role': row['role'], 'originalRGBANativeHex': row['rgbaHex'],
            'pairedOriginalAlphaNativeHex': row.get('pairedAlphaHex'), 'budget': budget}


def pool_key(row):
    return json.dumps([row['role'], row['originalRGBANativeHex'], row['pairedOriginalAlphaNativeHex'],
                       row['budget']], sort_keys=True, separators=(',', ':'))


class ReplayFitter:
    def __init__(self, pools):
        self.pools, self.calls, self.seconds = pools, [], 0.0
        self.identity = {'kind': 'retained_worker_option_replay_no_fit'}

    def fit_batch(self, requests):
        start = time.perf_counter()
        self.calls.append([row['id'] for row in requests])
        result = []
        for request in requests:
            key = pool_key(request)
            producer.require(key in self.pools, 'Replay source/alpha/budget absent')
            result.append({'id': request['id'], 'options': copy.deepcopy(self.pools[key]),
                           'provenance': {'kind': 'retained_pool_replay', 'poolSHA256': producer.digest(key.encode())}})
        self.seconds += time.perf_counter() - start
        return result


class TimedCodec:
    def __init__(self, codec):
        self.codec, self.calls, self.seconds = codec, 0, 0.0

    def decode(self, payload):
        start = time.perf_counter()
        try:
            self.calls += 1
            return self.codec.decode(payload)
        finally:
            self.seconds += time.perf_counter() - start

    def __getattr__(self, name):
        return getattr(self.codec, name)


def tiny_top(payload):
    header = bytearray(148)
    header[:4], header[84:88] = b'DDS ', b'DX10'
    for offset, value in ((4, 124), (8, 0x81007), (12, 4), (16, 4), (20, 16), (24, 1),
                          (76, 32), (80, 4), (108, 0x1000), (128, 98), (132, 3), (140, 1), (144, 1)):
        struct.pack_into('<I', header, offset, value)
    with _selector.Image.open(io.BytesIO(bytes(header) + payload)) as image:
        return _codec.np.asarray(image.convert('RGBA')).copy()[::-1]


def grid(rows, role, alphas=None):
    np = _codec.np
    width, height = min(256, len(rows)), (len(rows) + min(256, len(rows)) - 1) // min(256, len(rows))
    original = np.zeros((height * 4, width * 4, 4), dtype=np.uint8)
    contexts = [np.zeros(original.shape[:2], dtype=np.uint8) for _ in (alphas or [])]
    coordinates = []
    for index, row in enumerate(rows):
        x, y = index % width, index // width
        coordinates.append((x, y))
        original[y * 4:y * 4 + 4, x * 4:x * 4 + 4] = np.frombuffer(bytes.fromhex(row['originalRGBANativeHex']), dtype=np.uint8).reshape(4, 4, 4)[::-1]
        for context, alpha in zip(contexts, alphas or []):
            context[y * 4:y * 4 + 4, x * 4:x * 4 + 4] = np.frombuffer(bytes.fromhex(alpha), dtype=np.uint8).reshape(4, 4)[::-1]
    return original, coordinates, contexts


def normalized_provenance(value):
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if key == 'fitInputTrace':
                continue
            if key == 'provenance' and isinstance(item, dict) and item.get('pathBase') == 'corpus_output':
                result[key] = {'recordId': item['recordId'], 'pathBase': item['pathBase']}
            else:
                result[key] = normalized_provenance(item)
        return result
    if isinstance(value, (tuple, list)):
        return [normalized_provenance(item) for item in value]
    return value


def variant(module, label, case, output, fitter):
    np = _codec.np
    original, coordinates, alphas = grid(case['rows'], case['role'], case.get('alphas'))
    selection = module.Selection(original, case['role'], np, mask_policy='tail_then_sse')
    codec, considered = TimedCodec(_codec), []
    original_consider = selection.consider_owned
    score_seconds = 0.0
    def consider(*args):
        nonlocal score_seconds
        start = time.perf_counter()
        result = original_consider(*args)
        score_seconds += time.perf_counter() - start
        considered.append([args[0], args[1], args[2].hex(), normalized_provenance(args[-1]), result])
        return result
    selection.consider_owned = consider
    database = output / (case['name'] + '-' + label + '.sqlite')
    cache = module.OptionCache(database, {'fixture': case['name'], 'context': case['context'], 'kind': 'private-native-block-replay'})
    timings, cache_timings = {}, {'get': 0.0, 'put': 0.0}
    for method in ('get', 'put'):
        original_method = getattr(cache, method)
        def timed(*args, _method=method, _original=original_method):
            start = time.perf_counter()
            try:
                return _original(*args)
            finally:
                cache_timings[_method] += time.perf_counter() - start
        setattr(cache, method, timed)
    try:
        start = time.perf_counter()
        result = module.fit_residual(selection, coordinates, alphas, case['budget'], fitter, codec, cache,
                                     case['context'], tiny_top, len(coordinates), 3600)
        timings['coldSelectionWall'] = time.perf_counter() - start
        cold_considered = copy.deepcopy(considered)
        calls_before = len(fitter.calls)
        start = time.perf_counter()
        module.fit_residual(selection, coordinates, alphas, case['budget'], fitter, codec, cache,
                            case['context'], tiny_top, len(coordinates), 3600)
        timings['warmSelectionWall'] = time.perf_counter() - start
        producer.require(len(fitter.calls) == calls_before, 'Warm replay triggered a new fitting request')
        cache_rows = cache.connection.execute('SELECT key,value FROM options ORDER BY key').fetchall()
        normalized = [[key, normalized_provenance(json.loads(value))] for key, value in cache_rows]
        snapshots = {name: producer.digest(array.tobytes()) for name, array in
                     [('pixels', selection.pixels), ('payloads', selection.payloads), ('choice', selection.choice)]}
        snapshots['ranks'] = [producer.digest(array.tobytes()) for array in selection.ranks]
        snapshots['orderedWinners'] = normalized_provenance(selection.options)
        snapshots['considered'] = cold_considered
        snapshots['cache'] = normalized
        digest = producer.digest(json.dumps(snapshots, sort_keys=True, separators=(',', ':')).encode())
        return {'exactSelectionSHA256': digest, 'requests': fitter.calls, 'cacheRows': len(cache_rows),
                'phases': {**timings, 'cacheGet': cache_timings['get'], 'cachePut': cache_timings['put'],
                           'decode': codec.seconds, 'score': score_seconds, 'replayLookup': getattr(fitter, 'seconds', None)},
                'decoderCalls': codec.calls, 'blocks': len(coordinates), 'improvements': result['selectionImprovements']}
    finally:
        cache.close()


def go_contract(args, captured, pins, scopes, decoder_files):
    if not args.execute:
        return None
    if not args.go or not args.go_sha256:
        raise ValueError('Actual fitting requires explicit reviewed root GO and exact hash')
    producer.check(args.go, args.go_sha256)
    go = producer.read_json(args.go)
    producer.require(go.get('schema') == 'troop_dds_corpus_throughput_go/1' and go.get('executionApproved') is True
                     and go.get('sourceExport') == str(safe(Path(__file__).parents[3]))
                     and isinstance(go.get('sourceCommit'), str) and len(go['sourceCommit']) == 40
                     and all(char in '0123456789abcdef' for char in go['sourceCommit']),
                     'Reviewed committed source export GO required')
    producer.require(go.get('sourceHashes') == {path: row['sha256'] for path, row in captured.items()}
                     and go.get('inputPins') == pins and go.get('caseScopes') == scopes
                     and go.get('decoderFiles') == decoder_files,
                     'GO source/data/execution scope differs')
    producer.require('_captured_entry' in globals(), 'Actual worker execution requires locked captured-byte entry')
    return go


class ActualFitterTrace:
    def __init__(self, adapter, binding, folder):
        self.calls, self.children, self.phase_seconds = [], [], []
        self.last_child = None
        def sample(child):
            self.last_child = child
            return _pipeline.process_memory(child)
        self.actual = adapter.FastFitter(binding, folder, sample, _codec)
        self.identity = self.actual.identity

    def fit_batch(self, requests):
        self.calls.append([row['id'] for row in requests])
        self.last_child = None
        try:
            return self.actual.fit_batch(requests)
        finally:
            peak = _pipeline.process_memory(self.last_child) if self.last_child is not None else None
            self.children.append({'finalOsPeak': peak, 'known': peak is not None})
            self.phase_seconds.append(getattr(self.actual, 'last_batch_timing', None))

    def __getattr__(self, name):
        return getattr(self.actual, name)


def throughput(args, captured, deps):
    root, output = safe(args.work_root), safe(args.out)
    producer.require(root.name == 'bc7-dds-20261012' and root.parent.name == '_work'
                     and output.is_relative_to(root / 'conversion/corpus-producer-controls') and not output.exists(),
                     'Fresh isolated throughput control child required')
    producer.check(args.replay_audit, AUDIT_SHA)
    audit = producer.read_json(args.replay_audit)
    pins = {row['path']: row['sha256'] for row in audit['inputPins'] + audit['proofPins']}
    cache_path = safe(args.trial_cache)
    pins[str(cache_path)] = audit['cacheSHA256']
    for path, expected in pins.items():
        producer.check(path, expected)
    old_dir = safe(args.old_source_dir)
    producer.require(captured[str(old_dir / 'corpus_engine.py')]['sha256'] == OLD_ENGINE_SHA,
                     'Exact frozen old engine required')
    producer.require(captured[str(old_dir / 'corpus_producer.py')]['sha256'] == audit['sourceSHA256'],
                     'Exact frozen old producer required before source execution')
    old_engine = captured_module(old_dir / 'corpus_engine.py', captured[str(old_dir / 'corpus_engine.py')]['bytes'], 'throughput_old_engine')
    old_producer = captured_module(old_dir / 'corpus_producer.py', captured[str(old_dir / 'corpus_producer.py')]['bytes'], 'throughput_old_producer')
    with sqlite3.connect(cache_path.as_uri() + '?mode=ro', uri=True) as connection:
        retained_identity = json.loads(connection.execute('SELECT value FROM identity').fetchone()[0])
    context = producer.digest(json.dumps(retained_identity['job'], sort_keys=True).encode())
    batch_roots = sorted({safe(row['path']).parent for row in audit['proofPins']})
    producer.require(len(batch_roots) == 60, 'Exact retained sixty-batch cohort required')
    pools, blocks, original_groups, validation_times = {}, [], [], {'old': 0.0, 'new': 0.0}
    historical_peaks = []
    def saved(folder):
        input_path, output_path = folder / 'input.jsonl', folder / 'output.jsonl'
        input_bytes = input_path.read_bytes()
        raw_inputs = [producer.parse(line.decode('utf-8')) for line in input_bytes.splitlines()]
        header = raw_inputs[0]
        budget = {key: header[key] for key in ('configurations', 'starts', 'iterations')}
        requests = [native_request(row, budget) for row in raw_inputs[1:]]
        raw_outputs, output_sha = producer.capture_fit_output(output_path, producer.fit_batch_limits(requests))
        receipt = producer.read_json(folder / 'receipt.json')
        summary_bytes = (folder / 'worker.log').read_bytes()
        producer.require(len(summary_bytes) <= 8192 and len(summary_bytes.splitlines()) == 1, 'Bounded retained worker summary required')
        summary = producer.parse(summary_bytes.decode('utf-8'))
        producer.require(set(summary) == {'completed', 'candidates', 'fitSeconds', 'outputSHA256'}
                         and output_sha == summary['outputSHA256'] == receipt['outputSHA256']
                         and summary['completed'] == len(requests)
                         and summary['candidates'] == sum(len(row['candidates']) for row in raw_outputs[1:-1]),
                         'Actual captured saved output/worker summary hash differs')
        answers = []
        for name, module in (('old', old_producer), ('new', producer)):
            start = time.perf_counter()
            answers.append(module.fast_result_contract(requests, raw_outputs, producer.digest(input_bytes),
                                                       receipt['binding']['binarySHA256'], '9.0.13', _codec))
            validation_times[name] += time.perf_counter() - start
        producer.require(answers[0] == answers[1], 'Saved actual old/new candidate contract differs')
        for request, response in zip(requests, answers[0]):
            key = pool_key(request)
            producer.require(key not in pools or pools[key] == response['options'], 'Conflicting exact replay source pool')
            pools[key] = response['options']
        historical_peaks.append(receipt['observedWorkerPeak'])
        return requests
    for folder in batch_roots:
        requests = saved(folder)
        original_groups.append([row['id'] for row in requests])
        producer.require(1 <= len(requests) <= 64, 'Retained legacy group exceeds64')
        blocks.extend(requests)
        # Alias padding uses exact retained source bytes, not synthesized pixels.
        # It reproduces the sixty original64-coordinate scheduling boundaries.
        blocks.extend([blocks[0]] * (64 - len(requests)))
    producer.require(sum(map(len, original_groups)) == 3520, 'Exact3520 retained requests required')
    cases = [{'name': 'actual3520-low', 'role': 'colour', 'budget': producer.BUDGETS[0],
              'rows': blocks, 'context': context, 'retainedRequests': 3520, 'aliasPadding': len(blocks) - 3520}]
    # Supplemental budgets use tiny saved native records, with controlled alpha
    # contexts expressly distinct from a claim of real corpus alpha provenance.
    supplement = safe(args.supplement_root)
    for number, (input_name, output_name) in enumerate((('input-0005.jsonl', 'output-0005.jsonl'),
                                                       ('input-0011.jsonl', 'output-0011.jsonl'),
                                                       ('input-0009.jsonl', 'output-0009.jsonl'))):
        input_path, output_path = supplement / input_name, supplement / output_name
        input_bytes, output_bytes = input_path.read_bytes(), output_path.read_bytes()
        pins[str(input_path)], pins[str(output_path)] = producer.digest(input_bytes), producer.digest(output_bytes)
        raw_in = [producer.parse(line.decode('utf-8')) for line in input_bytes.splitlines()]
        raw_out = [producer.parse(line.decode('utf-8')) for line in output_bytes.splitlines()]
        for role in ('colour', 'mask'):
            index = next(i for i, row in enumerate(raw_in[1:], 1) if row['role'] == role)
            request = native_request(raw_in[index], producer.BUDGETS[number])
            allowed = {tuple(row) for row in producer.BUDGETS[number]['configurations']}
            options = [{key: option[key] for key in ('payloadHex', 'mode', 'rotation', 'indexSelector')}
                       for option in raw_out[index]['candidates'] if (option['mode'], option['rotation'], option['indexSelector']) in allowed]
            engine.response_contract([request], [{'id': request['id'], 'options': options}])
            alpha = request['pairedOriginalAlphaNativeHex']
            alphas = [alpha, bytes(value ^ 255 for value in bytes.fromhex(alpha)).hex()] if alpha else None
            for item in alphas or [None]:
                controlled = dict(request, pairedOriginalAlphaNativeHex=item)
                pools[pool_key(controlled)] = options
            cases.append({'name': 'controlled-' + role + '-budget' + str(number), 'role': role,
                          'budget': producer.BUDGETS[number], 'rows': [request] * 65, 'alphas': alphas,
                          'context': 'controlled-saved-native-budget-' + str(number),
                          'sourceRecordId': raw_in[index]['id'], 'candidateOrigin': 'saved-options-with-budget-filter; second-alpha-controlled-bitwise-complement'})
    scopes = [{key: value for key, value in case.items() if key not in ('rows', 'alphas')}
              | {'coordinateCount': len(case['rows']), 'alphaContexts': case.get('alphas')} for case in cases]
    go = go_contract(args, captured, pins, scopes, deps)
    before = {**deps, **pins, **{path: row['sha256'] for path, row in captured.items()}, str(safe(args.replay_audit)): AUDIT_SHA}
    if args.execute:
        before[str(safe(args.go))] = args.go_sha256
    output.mkdir(parents=True, exist_ok=False)
    producer.write_json(output / 'ALL_INPUTS_BEFORE.json', before)
    producer.write_json(output / 'CASE_SCOPE.json', scopes)
    results, peak, failure, closure_complete = [], {}, None, False
    handle = type('ParentHandle', (), {'_handle': ctypes.windll.kernel32.GetCurrentProcess()})() if os.name == 'nt' else None
    def parent_sample():
        for key, value in (_pipeline.process_memory(handle) or {}).items() if handle else []:
            peak[key] = max(peak.get(key, 0), value)
    try:
        parent_sample()
        if args.interrupt_control == 'KeyboardInterrupt':
            raise KeyboardInterrupt('private reporting-path interruption control')
        if args.interrupt_control == 'SystemExit':
            raise SystemExit('private reporting-path interruption control')
        for case in cases:
            variants = []
            for label, module, adapter in (('old64', old_engine, old_producer), ('new256', engine, producer)):
                if args.execute:
                    binding = go['fitter']
                    fitter = ActualFitterTrace(adapter, binding, output / (case['name'] + '-' + label + '-batches'))
                else:
                    fitter = ReplayFitter(pools)
                with read_locks(fitter.files if args.execute else []):
                    result = variant(module, label, case, output, fitter)
                variants.append(result)
                parent_sample()
                if args.execute:
                    fitter.boundary(complete=True)
                    result['actualBatchReceipts'] = [str(path) for path in sorted(fitter.folder.glob('batch-*/receipt.json'))]
                    result['lastBatchTiming'] = getattr(fitter, 'last_batch_timing', None)
                    result['allChildFinallyOsPeaks'] = fitter.children
                    result['allBatchPhaseTimings'] = fitter.phase_seconds
                    producer.require(all(row['known'] for row in fitter.children), 'Actual child finally OS peak unknown')
            producer.require(variants[0]['exactSelectionSHA256'] == variants[1]['exactSelectionSHA256'],
                             'Exact old/new candidates/cache keys/ordered winners differ: ' + case['name'])
            if case['name'] == 'actual3520-low':
                producer.require(variants[0]['requests'] == original_groups, 'Legacy64 replay no longer matches saved sixty original request groups')
                producer.require(sum(map(len, variants[1]['requests'])) == 3520, 'New grouping duplicated or lost original fit requests')
            results.append({'case': case['name'], 'passed': True, 'variants': variants})
        for path, expected in before.items():
            producer.check(path, expected)
        producer.require({path: row['sha256'] for path, row in _selector.dependency_inventory()['files'].items()} == deps,
                         'Complete decoder tree changed')
        producer.write_json(output / 'ALL_INPUTS_AFTER.json', {path: producer.sha(path) for path in before})
        closure_complete = True
    except BaseException as error:
        failure = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        parent_sample()
        producer.write_json(output / 'RESULT.json', {'schema': 'troop_dds_corpus_throughput_replay/1',
            'passed': failure is None and closure_complete and len(results) == 7,
            'failure': failure, 'closureComplete': closure_complete,
            'mode': 'actual-fit' if args.execute else 'saved-response-replay-no-fit',
            'actualWorkerInvocations': None if args.execute else 0, 'validationSeconds': validation_times,
            'parentFinallyOsPeak': peak, 'historicalWorkerPeaksNotCurrentMeasurements': historical_peaks,
            'cases': results, 'caseScopes': scopes, 'sourceAndInputBeforeEndStable': closure_complete,
            'capturedEntryBeforeHelperImports': '_captured_entry' in globals(),
            'limits': 'Bootstrap stdlib/interpreter native dependencies precede capture. Owned execution re-enters captured script bytes under immutable read locks before NumPy/Pillow or owned helper imports. Only retained4x4 native blocks/controlled alpha contexts; no originalpage decode, DDS assembly, fullframes/canonical/trial/game proof or writes.'})
    print(json.dumps({'passed': True, 'cases': len(results), 'actualFit': args.execute, 'parentFinallyOsPeak': peak}))
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-receipt', type=Path)
    parser.add_argument('--build-receipt-sha256')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--throughput', action='store_true')
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--go', type=Path)
    parser.add_argument('--go-sha256')
    parser.add_argument('--work-root', type=Path)
    parser.add_argument('--old-source-dir', type=Path)
    parser.add_argument('--replay-audit', type=Path)
    parser.add_argument('--trial-cache', type=Path)
    parser.add_argument('--supplement-root', type=Path)
    parser.add_argument('--interrupt-control', choices=('KeyboardInterrupt', 'SystemExit'))
    arguments = parser.parse_args()
    if not arguments.throughput and not arguments.execute:
        parser.error('Historical adapter control invokes actual fitting; explicit --execute and reviewed GO required')
    if arguments.throughput and any(value is None for value in (arguments.work_root, arguments.old_source_dir,
                                                               arguments.replay_audit, arguments.trial_cache, arguments.supplement_root)):
        parser.error('Throughput replay requires all explicit retained input roots')
    if arguments.execute and (not arguments.go or not arguments.go_sha256):
        parser.error('Actual fitting needs an explicit reviewed GO binding; no fit was invoked')
    if arguments.execute and arguments.interrupt_control:
        parser.error('Interruption controls are replay-only; no actual worker allowed')
    if '_captured_entry' not in globals():
        if 'numpy' in sys.modules or 'PIL.Image' in sys.modules:
            raise ValueError('Decoder modules imported before immutable input capture')
        captured = capture_sources(arguments.old_source_dir)
        dependencies = decoder_files_before_import()
        locks = [*captured, *dependencies]
        if arguments.execute:
            if hash_file(arguments.go) != arguments.go_sha256:
                raise ValueError('Reviewed GO hash differs before captured execution')
            locks.append(str(safe(arguments.go)))
        with read_locks(locks):
            for path, row in captured.items():
                if hash_file(path) != row['sha256']:
                    raise ValueError('Source changed before locked captured-byte entry')
            namespace = {'__name__': '__main__', '__file__': str(safe(__file__)),
                         '_captured_entry': (captured, dependencies)}
            exec(compile(captured[str(safe(__file__))]['bytes'], str(safe(__file__)), 'exec'), namespace)
    else:
        captured, dependencies = _captured_entry
        _codec, _selector, _pipeline = bootstrap(captured, dependencies)
        if arguments.throughput:
            result = throughput(arguments, captured, dependencies)
        else:
            go_contract(arguments, captured, dependencies, [{'manufacturedRecordsPerBatch': 256, 'freshProcesses': 2}], dependencies)
            result = run(arguments)
        for path, row in captured.items():
            if hash_file(path) != row['sha256']:
                raise ValueError('Captured execution source drift: ' + path)
        raise SystemExit(result)
