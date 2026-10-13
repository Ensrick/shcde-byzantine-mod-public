"""NEW portable test-only ledger role; no native worker/art/game."""
import sys
sys.dont_write_bytecode = True
ROLE = 'ledger'
if globals().get("_CAPTURED_BODY"):
    import copy, hashlib, json, pathlib
    def controls(env, args):
        g, r, t, out = env.guard, env.resource, env.transaction, env.out
        sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
        class Volume:
            def unit(self, unused): return 1024 ** 2
            def free(self, unused): return 160 * 1024 ** 3
            def allocated(self, path): return ((path.stat().st_size + 1024 ** 2 - 1) // 1024 ** 2) * 1024 ** 2
        policy = {'reserveBytes': 16 * 1024 ** 3, 'temporaryBytes': 335347712, 'maximumAdditionalBytes': 96 * 1024 ** 3,
                  'finalizerReserveBytes': 16 * 1024 ** 3, 'directoryEntryReserveBytes': 1024 ** 2,
                  'cacheMaximumBytes': 1024 ** 3, 'controlReserveBytes': 512 * 1024 ** 2}
        bindings = {'sourceCommit': '1' * 40, 'recipeSHA256': '2' * 64, 'sourceBindingsSHA256': '3' * 64, 'fitterBindingSHA256': '4' * 64}
        job = 'a' * 64
        recipe = {'schema': 'troop_dds_corpus_repair_recipe/3', 'resourceMode': 'allocated_batch_stored_traces', 'diskPolicy': policy}
        scope_expected = {(job, 0): {'role': 'colour', 'maximumRequests': 1, 'maximumBatches': 1, 'budget': g.BUDGETS[0]}}
        scope_raw = {'logicalBytes': 8 * 1024 ** 2 + 3 * policy['cacheMaximumBytes'] + 4 * 1024 ** 2 + policy['temporaryBytes'], 'fileSlots': 5, 'directorySlots': 1}
        bounds = {(phase, job, 0): scope_raw for phase in ('fit_stage_open', 'fit_stage_close')}
        bounds[('job_setup_official', job, None)] = {'logicalBytes': 8 * 1024 ** 2, 'fileSlots': 2, 'directorySlots': 3}
        # One pure protocol request: manufactured bounded metadata, not an atlas/fit.
        request = {'id': 'b' * 64, 'role': 'colour', 'rgbaHex': '00' * 64}
        header = {'schema': 'troop_dds_fast_bc7_fit_batch/1', 'pixelOrder': 'native-bottom-up-x+4*y', 'records': 1, **g.BUDGETS[0]}
        identity, stage = g.batch_protocol_identity(header, [request])
        batch = dict(identity, index=0)
        owned = out / 'owned'; owned.mkdir()
        ledger = r.BatchLedger(owned, policy, bindings, Volume())
        ledger.admit('job_setup_official', 8 * 1024 ** 2, 2, 3, job=job)
        cache = owned / ('jobs/' + job + '/owned-options.sqlite'); cache.parent.mkdir(parents=True)
        ledger.settle()
        scope_id = ledger.begin_fit_scope(job, 0, 'colour', 1, 1, g.BUDGETS[0])
        ledger.admit('fit_stage_open', **{'logical': scope_raw['logicalBytes'], 'files': 5, 'directories': 1}, job=job, stage=0)
        ledger.open_mutable_cache(cache)
        ledger.guard_cache_write(); cache.write_bytes(b'named controlled cache, not SQLite'); ledger.settle()
        upper = g.batch_upper(policy, 1024 ** 2, batch)
        ledger.admit('fit_batch', upper['logicalBytes'], 10, 2, job=job, stage=0, batch=batch)
        folder = cache.parent / 'fit-batches/batch-000000'; folder.mkdir(parents=True)
        raw = {'input.jsonl': (json.dumps(header, separators=(',', ':')) + '\n' + json.dumps(request, separators=(',', ':')) + '\n').encode(),
               'output.jsonl': b'controlled raw output, no native candidates\n', 'receipt.json': b'{"controlled":true}\n', 'worker.log': b'controlled log\n'}
        for name, data in raw.items(): (folder / name).write_bytes(data)
        expected = {name: {'source': (folder / name).relative_to(owned).as_posix(), 'bytes': len(data), 'sha256': sha(folder / name)} for name, data in raw.items()}
        sealed = r.seal_batch(owned, folder, ledger, {name: len(data) for name, data in raw.items()}, expected)
        # Post-return write remains in this batch lease; no source/pixel/worker work.
        ledger.guard_cache_write(); cache.write_bytes(cache.read_bytes() + b' late-put'); ledger.settle()
        ledger.admit('fit_stage_close', scope_raw['logicalBytes'], 5, 1, job=job, stage=0)
        ledger.guard_cache_write(); ledger.close_mutable_cache(); ledger.settle(); ledger.end_fit_scope(); closed = ledger.finish(True)
        result = g.batch_resource_ledger(ledger.path, recipe, bindings, bounds, scope_expected)
        assert result['settledFitBatches'] == 1 and len(result['scopes']) == 1
        assert result['files'][cache.relative_to(owned).as_posix()]['sha256'] == sha(cache)
        rows = [json.loads(line) for line in ledger.path.read_text().splitlines()]
        checks = [{'name': 'actual-producer-batch-ledger-post-return-cache-and-close-GREEN', 'passed': True}]
        for name, mutate in (
            ('wrong-scope-job', lambda x: next(row for row in x if row['event'] == 'fit_scope_begin').update(job='c' * 64)),
            ('wrong-scope-budget', lambda x: next(row for row in x if row['event'] == 'fit_scope_begin').update(budget=g.BUDGETS[1])),
            ('wrong-stage-owner', lambda x: next(row for row in x if row.get('phase') == 'fit_batch').update(stageScopeId='0' * 32 + ':1')),
            ('wrong-batch-index', lambda x: next(row for row in x if row.get('phase') == 'fit_batch')['batch'].update(index=2)),
            ('wrong-batch-count', lambda x: next(row for row in x if row.get('phase') == 'fit_batch')['batch'].update(recordCount=257)),
            ('wrong-bound', lambda x: next(row for row in x if row.get('phase') == 'fit_batch')['upperBound'].update(logicalBytes=1)),
            ('wrong-free-space', lambda x: next(row for row in x if row.get('phase') == 'fit_batch')['observed'].update(freeBytes=0)),
            ('wrong-batch-footer-count', lambda x: x[-1].update(settledFitBatches=2)),
            ('scope-footer-omitted', lambda x: x.pop(-2)),
        ):
            changed = copy.deepcopy(rows); mutate(changed)
            p = out / (name + '.jsonl'); p.write_bytes(b''.join(r.json_bytes(row) for row in changed))
            try: g.batch_resource_ledger(p, recipe, bindings, bounds, scope_expected)
            except (RuntimeError, KeyError): checks.append({'name': name, 'passed': True, 'expectedRefusal': True})
            else: raise AssertionError('Accepted malformed ' + name)
        assert len(checks) == 10
        return {'schema': 'troop_dds_portable_batch_ledger_controls/1', 'passed': True, 'count': len(checks), 'checks': checks,
                'boundary': 'Original10 assertions; volume/cache/raw worker are named manufactured metadata. Actual captured producer ledger/seal and consumer, no fit/native/page.'}
elif __name__ == '__main__':
    import hashlib, pathlib, types
    def pinned_arg(flag):
        if sys.argv.count(flag) != 1: raise SystemExit('Exactly one ' + flag + ' required')
        return sys.argv[sys.argv.index(flag) + 1]
    entry = pathlib.Path(__file__).absolute()
    own = entry.read_bytes(); expected = pinned_arg('--self-sha256')
    if hashlib.sha256(own).hexdigest() != expected: raise SystemExit('Executing test source SHA differs')
    support = entry.with_name('batch_control_support.py'); raw = support.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pinned_arg('--support-sha256'): raise SystemExit('Executing support SHA differs')
    module = types.ModuleType('captured_batch_control_support'); module.__file__ = str(support)
    exec(compile(raw, str(support), 'exec', dont_inherit=True), module.__dict__)
    module.launch(entry, own, expected, ROLE)
