"""Test-only captured source/explicit data runner; never a production guard."""
import sys


def launch(entry, captured_entry, expected_entry, role):
    # Interpreter and these stdlib bootstrap modules are the declared trusted
    # bootstrap. All declared files are locked before owned module execution.
    import argparse, ctypes, hashlib, importlib.machinery, json, os, pathlib, re, stat, traceback, types
    Path = pathlib.Path
    def require(value, reason):
        if not value: raise ValueError(reason)
    def sha(data): return hashlib.sha256(data).hexdigest()
    def path(value):
        require(isinstance(value, str) and Path(value).is_absolute() and '..' not in value.replace('\\', '/').split('/'), 'Explicit absolute path required')
        return Path(os.path.abspath(value))
    def ancestry(p):
        for q in (p, *p.parents):
            if q.exists():
                info = q.lstat()
                require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400, 'Reparse/symlink ancestry refused: ' + str(q))
    parser = argparse.ArgumentParser()
    for flag in ('source-dir', 'self-sha256', 'support-sha256', 'source-inventory', 'source-inventory-sha256',
                 'runtime-inventory', 'runtime-inventory-sha256', 'producer-resource', 'producer-resource-sha256',
                 'previous-guard', 'previous-guard-sha256', 'work-root', 'out'):
        parser.add_argument('--' + flag, required=True)
    if role == 'metadata':
        for flag in ('matrix', 'matrix-sha256', 'recipe', 'recipe-sha256'): parser.add_argument('--' + flag, required=True)
    if role == 'semantics':
        for flag in ('fixture-inventory', 'fixture-inventory-sha256', 'failed-batch-guard', 'failed-batch-guard-sha256'):
            parser.add_argument('--' + flag, required=True)
    args = parser.parse_args()
    require(sys.flags.optimize == 0, 'Assertion-preserving Python execution required')
    for key, value in vars(args).items():
        if key.endswith('sha256'): require(re.fullmatch('[0-9a-f]{64}', value) is not None, 'Lowercase SHA256 required: ' + key)
    names = {'ledger': 'test_batch_ledger_portable.py', 'metadata': 'test_batch_metadata_portable.py',
             'semantics': 'test_batch_semantics_portable.py'}
    entry = path(str(entry)); source = path(args.source_dir); support = source / 'batch_control_support.py'
    require(role in names and entry.name == names[role] and entry.parent == source, 'Source dir must equal exact executed entry parent/role')
    require(sha(captured_entry) == expected_entry == args.self_sha256, 'Captured executed entry SHA differs')
    work = path(args.work_root); out = path(args.out)
    ancestry(source); ancestry(work); ancestry(out)
    require(work.drive.upper() == 'C:' and '_work' in work.parts and work.is_dir()
            and out.parent == work and not out.exists() and not source.is_relative_to(out)
            and not out.is_relative_to(source), 'Fresh owned C work/output namespace required')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    kernel.CreateFileW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]; kernel.CloseHandle.restype = ctypes.c_int
    handles, before, data = [], {}, {}
    checked_ancestry = set()
    def cached_ancestry(p):
        for q in (p, *p.parents):
            key = str(q)
            if key not in checked_ancestry and q.exists():
                info = q.lstat()
                require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400, 'Reparse/symlink input ancestry refused: ' + key)
                checked_ancestry.add(key)
    kernel.GetFinalPathNameByHandleW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32]
    kernel.GetFinalPathNameByHandleW.restype = ctypes.c_uint32
    def capture(value, expected=None):
        p = path(str(value)); cached_ancestry(p); key = str(p)
        require(p.is_file(), 'Regular input absent: ' + key)
        if key not in data:
            h = kernel.CreateFileW(key, 0x80000000, 1, None, 3, 0x80, None)
            require(h not in (None, ctypes.c_void_p(-1).value), 'Read-sharing lock failed: ' + key)
            handles.append(h)
            actual_path = ctypes.create_unicode_buffer(32768)
            size = kernel.GetFinalPathNameByHandleW(h, actual_path, len(actual_path), 0)
            require(0 < size < len(actual_path) and os.path.normcase(os.path.normpath(actual_path.value.removeprefix('\\\\?\\')))
                    == os.path.normcase(os.path.normpath(key)), 'Opened physical input path/ancestry alias differs: ' + key)
            raw = p.read_bytes(); info = p.stat()
            data[key] = raw; before[key] = {'sha256': sha(raw), 'bytes': len(raw), 'mtimeNs': info.st_mtime_ns,
                                          'inode': info.st_ino, 'device': info.st_dev}
        raw = data[key]
        require(expected is None or sha(raw) == expected, 'Pinned input SHA differs: ' + key)
        return raw
    def read(value, expected=None): return json.loads(capture(value, expected))
    def mod(name, value, injected=None):
        p = path(str(value)); raw = capture(p)
        module = types.ModuleType(name); module.__file__ = str(p)
        if injected: module.__dict__.update(injected)
        sys.modules[name] = module
        exec(compile(raw, str(p), 'exec', dont_inherit=True), module.__dict__)
        return module
    old_loader = importlib.machinery.SourceFileLoader.get_code
    created, failure, result, after, closed, secondary_faults = False, None, {}, {}, [], []
    def fault(error, phase):
        nonlocal failure
        record = {'type': type(error).__name__[:128], 'error': 'Error text unavailable', 'phase': phase}
        if failure is None: failure = record
        elif len(secondary_faults) < 2: secondary_faults.append(record)
        try: record['error'] = str(error)[:4096]
        except BaseException: pass
        return record
    def correct_counts(value):
        expected = {'ledger': {'count': 10}, 'metadata': {'count': 3042, 'comparedBatchScopeRows': 3042},
                    'semantics': {'semanticNegativeCount': 26, 'focusedControlCount': 18, 'traceControlCount': 44}}[role]
        return type(value) is dict and value.get('passed') is True and all(
            type(value.get(key)) is int and value[key] == count for key, count in expected.items())
    try:
        require(capture(entry, args.self_sha256) == captured_entry, 'Captured entry differs from locked actual source')
        capture(support, args.support_sha256)
        inventory = read(args.source_inventory, args.source_inventory_sha256)
        require(set(inventory) == {'schema', 'files'} and inventory['schema'] == 'troop_dds_test_source_roles/1'
                and isinstance(inventory['files'], dict), 'Source inventory schema differs')
        required = {entry.name, support.name, 'corpus_native_guard.py', 'transaction.py'}
        if role == 'semantics': required.add('test_batch_trace.py')
        require(required <= set(inventory['files']), 'Missing mandatory source role')
        for name, pin in inventory['files'].items():
            require(re.fullmatch('[A-Za-z0-9_]+[.]py', name) and re.fullmatch('[0-9a-f]{64}', pin), 'Source inventory basename/hash differs')
            capture(source / name, pin)
        require(inventory['files'][entry.name] == args.self_sha256 and inventory['files'][support.name] == args.support_sha256,
                'CLI/source inventory raw pins differ')
        runtime = read(args.runtime_inventory, args.runtime_inventory_sha256)
        require(set(runtime) == {'schema', 'inputs'} and runtime['schema'] == 'troop_dds_test_runtime_inputs/1'
                and isinstance(runtime['inputs'], dict) and str(path(sys.executable)) in runtime['inputs'], 'Explicit runtime inventory/interpreter missing')
        for name, pin in runtime['inputs'].items():
            require(re.fullmatch('[0-9a-f]{64}', pin), 'Runtime input pin differs')
            capture(name, pin)
        capture(args.producer_resource, args.producer_resource_sha256)
        capture(args.previous_guard, args.previous_guard_sha256)
        fixture_raw = {}
        if role == 'metadata':
            read(args.matrix, args.matrix_sha256); read(args.recipe, args.recipe_sha256)
        if role == 'semantics':
            capture(args.failed_batch_guard, args.failed_batch_guard_sha256)
            fixture = read(args.fixture_inventory, args.fixture_inventory_sha256)
            require(set(fixture) == {'schema', 'actualBatch', 'tinyBatches', 'workerBuild'}
                    and fixture['schema'] == 'troop_dds_retained_batch_fixtures/1' and type(fixture['tinyBatches']) is list
                    and len(fixture['tinyBatches']) == 6, 'Exact retained fixture inventory differs')
            seen = set()
            for label, batch in [('actual', fixture['actualBatch'])] + [('tiny', b) for b in fixture['tinyBatches']]:
                require(set(batch) == ({'root', 'members'} if label == 'actual' else {'root', 'members', 'role', 'stage'}), 'Fixture role fieldset differs')
                root = path(batch['root'])
                require(set(batch['members']) == {'input.jsonl', 'output.jsonl', 'receipt.json', 'worker.log'}, 'Fixture raw4 membership differs')
                raw = {}
                for leaf, row in batch['members'].items():
                    require(set(row) == {'source', 'sha256'} and path(row['source']) == root / leaf, 'Fixture member path/role differs')
                    raw[leaf] = capture(row['source'], row['sha256'])
                worker_binding = json.loads(raw['receipt.json'])['binding']
                capture(worker_binding['worker'], worker_binding['binarySHA256'])
                capture(worker_binding['buildReceipt'], worker_binding['buildReceiptSHA256'])
                if label == 'actual': fixture_raw['actual'] = (root, raw)
                else:
                    key = batch['role'], batch['stage']
                    require(key in {(r, s) for r in ('colour', 'mask') for s in range(3)} and key not in seen, 'Duplicate/wrong tiny role/stage')
                    seen.add(key); fixture_raw[key] = (root, raw)
            build_ref = fixture['workerBuild']
            require(set(build_ref) == {'source', 'sha256'}, 'Worker build fixture role differs')
            build = read(build_ref['source'], build_ref['sha256'])
            require(build['passed'] is True and build['sourceBefore'] == build['sourceAfter'], 'Retained worker source closure differs')
            for p, row in build['sourceBefore'].items(): capture(p, row['sha256'])
        # Input/output validation completed before the first write or owned import.
        def audit(event, values):
            if event == 'subprocess.Popen': raise ValueError('Actual child/worker execution forbidden')
            if event == 'open':
                p, mode, flags = values
                writing = (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (type(flags) is int and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
                if writing and isinstance(p, (str, bytes, os.PathLike)):
                    require(path(os.fsdecode(p)).is_relative_to(out), 'Write outside exact fresh C test output refused')
            if event in ('os.remove', 'os.rmdir', 'os.mkdir', 'os.rename'):
                count = 2 if event == 'os.rename' else 1
                for p in values[:count]: require(path(os.fsdecode(p)).is_relative_to(out), 'Filesystem mutation outside owned output refused')
        sys.addaudithook(audit)
        def loader_code(loader, fullname):
            p = path(loader.path)
            require(str(p) in data, 'Uncaptured Python source import: ' + str(p))
            return compile(capture(p), str(p), 'exec', dont_inherit=True)
        importlib.machinery.SourceFileLoader.get_code = loader_code
        out.mkdir(); created = True
        transaction = mod('transaction', source / 'transaction.py')
        guard = mod('corpus_native_guard', source / 'corpus_native_guard.py', {'t': transaction})
        resource = mod('portable_producer_resource', args.producer_resource)
        environment = types.SimpleNamespace(args=args, out=out, source=source, guard=guard, transaction=transaction,
            resource=resource, capture=capture, read=read, module=mod, require=require, sha=lambda p: sha(capture(p)),
            fixtures=fixture_raw, sourceInventory=inventory)
        body = types.ModuleType('captured_portable_' + role); body.__file__ = str(entry)
        body.__dict__['_CAPTURED_BODY'] = True
        exec(compile(captured_entry, str(entry), 'exec', dont_inherit=True), body.__dict__)
        returned = body.controls(environment, args)
        if type(returned) is not dict: raise TypeError('Control result must be an exact dict')
        result = returned
        require(result['passed'] is True, 'Focused controls did not pass')
        require(correct_counts(result), 'Focused control role counts must be exact integers')
    except BaseException as error:
        primary = fault(error, 'controls-or-input')
        try: primary['traceback'] = traceback.format_exc()[:16384]
        except BaseException as formatting_error: fault(formatting_error, 'traceback-format')
    finally:
        importlib.machinery.SourceFileLoader.get_code = old_loader
        for p, row in before.items():
            try:
                current = Path(p); raw = current.read_bytes(); info = current.stat()
                after[p] = {'sha256': sha(raw), 'bytes': len(raw), 'mtimeNs': info.st_mtime_ns,
                            'inode': info.st_ino, 'device': info.st_dev}
            except BaseException as error:
                record = fault(error, 'closing-input'); after[p] = {'failure': record['error']}
        for h in reversed(handles):
            try:
                ok = bool(kernel.CloseHandle(h)); closed.append(ok)
                if not ok: fault(OSError('CloseHandle returned failure'), 'closing-handle')
            except BaseException as error:
                closed.append(False); fault(error, 'closing-handle')
        if before != after and failure is None: fault(ValueError('Source/runtime closing identity differs'), 'closing-identity')
        valid_result = correct_counts(result)
        result.update({'passed': valid_result and failure is None and before == after and all(closed), 'failure': failure,
            'secondaryFaults': secondary_faults,
            'testRole': role, 'executedEntry': str(entry), 'executedEntrySHA256': sha(captured_entry),
            'sourceDirectory': str(source), 'sourceAndDependencyBeforeEndStable': before == after,
            'inputsBefore': before, 'inputsAfter': after, 'readHandleCount': len(handles),
            'allCloseHandleReturnsSucceeded': all(closed) and len(closed) == len(handles),
            'actualFitterEncoderOriginalPageDWriteGame': False, 'nativeLibraryExecution': False,
            'independentReview': 'PENDING_SEPARATE_REVIEWER', 'untouchedCommittedExportProof': False,
            'bootstrapBoundary': 'Trusted Python/stdlib bootstrap, then captured exact self/support/owned module bytes under declared actual paths; locked declared runtime/native tree before owned imports.'})
        receipt_path = None
        if created:
            try:
                wire = (json.dumps(result, indent=2, allow_nan=False) + '\n').encode('utf-8')
                require(len(wire) <= 16 * 1024 ** 2, 'Control receipt serialization bound exceeded')
                pending = out / 'RECEIPT.pending.json'
                with pending.open('xb') as stream:
                    stream.write(wire); stream.flush(); os.fsync(stream.fileno())
                pending.replace(out / 'RECEIPT.json'); receipt_path = str(out / 'RECEIPT.json')
            except BaseException as writer_error:
                fault(writer_error, 'receipt-writer')
                result['passed'] = False; result['failure'] = failure
                # No user/control payload is copied into the bounded failure
                # fallback. Pending partial bytes are retained as evidence.
                fallback = {'schema': 'troop_dds_portable_test_failure/1', 'passed': False, 'failure': failure,
                    'secondaryFaults': secondary_faults, 'testRole': role, 'executedEntry': str(entry),
                    'sourceAndDependencyBeforeEndStable': before == after,
                    'allCloseHandleReturnsSucceeded': all(closed) and len(closed) == len(handles),
                    'receiptWriterFailed': True, 'actualFitterEncoderOriginalPageDWriteGame': False}
                try:
                    fallback_wire = (json.dumps(fallback, allow_nan=False) + '\n').encode('utf-8')
                    require(len(fallback_wire) <= 32768, 'Failure fallback bound exceeded')
                    with (out / 'FAILED_RECEIPT.json').open('xb') as stream:
                        stream.write(fallback_wire); stream.flush(); os.fsync(stream.fileno())
                    receipt_path = str(out / 'FAILED_RECEIPT.json')
                except BaseException as fallback_error:
                    fault(fallback_error, 'failure-receipt-writer')
                    try: sys.stderr.write(json.dumps({'passed': False, 'failure': failure, 'secondaryFaults': secondary_faults,
                        'durableReceiptUnavailable': True}, allow_nan=False)[:32768] + '\n')
                    except BaseException: pass
        print(json.dumps({'passed': result['passed'], 'role': role, 'failure': failure['error'] if failure else None,
                         'receipt': receipt_path,
                         'semanticNegativeCount': result.get('semanticNegativeCount'), 'focusedControlCount': result.get('focusedControlCount'),
                         'count': result.get('count'), 'comparedBatchScopeRows': result.get('comparedBatchScopeRows')}))
    if not result['passed']: raise SystemExit(1)
