"""Private allocation prototype controls: manufactured bytes, no real fitting.

VolumeDouble is explicit. Actual FastFitter/engine/cache/sealer code executes;
Popen only writes manufactured protocol rows. No actual atlas, D write or game.
"""
import sys
sys.dont_write_bytecode = True
if sys.flags.optimize != 0:
    raise SystemExit('Portable test assertions require optimization disabled (optimize=0)')
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import os
import stat
from pathlib import Path
import types
import unittest
from unittest.mock import patch


def file_hash(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


BASELINE_SHA256 = '72d998480f5e90b0b6e35fbd34a922496c57f8c65abf48cd23ff54c3da962fb4'
PREVIOUS_PINS = {'corpus_resource.py': 'bdb4fa14a82a20a0526704e59f5acd6fc84bc5c1baf291e7dbf2fb10a8705860',
                 'corpus_producer.py': 'eb442c4645bcf6d13a084b130b1d9621e4555785ea0f1743cebebf242ee2ec46',
                 'corpus_engine.py': '1b51174d60e976b0597ce06a4b0915aecafb4d7e1101939be24935e31b1c57ad'}


def cli_require(value, reason):
    if not value:
        raise ValueError('Portable test input refusal: ' + reason)


def cli_path(path):
    path = Path(path)
    cli_require(path.drive.lower() == 'c:' and '..' not in path.parts, 'owned absolute C path required')
    path = Path(os.path.abspath(path))
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        cli_require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                    'reparse/symlink ancestry refused')
    return path


def cli_pin(path):
    with path.open('rb') as stream:
        return {'bytes': path.stat().st_size, 'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}


def portable_inputs(args):
    #Validate namespace/identities with stdlib only, before owned or decoder imports.
    source, work = cli_path(args.source_dir), cli_path(args.work_root)
    cli_require(source == cli_path(__file__).parent and source.is_dir(), 'source-dir must equal executed runner parent')
    cli_require(work.name == 'bc7-dds-20261012' and work.parent.name == '_work' and work.is_dir()
                and source.is_relative_to(work), 'captured C work-root/source ownership differs')
    base, previous, output = cli_path(args.baseline), cli_path(args.previous_source), cli_path(args.out)
    namespace = work / 'conversion/resource-batch-controls'
    cli_require(output != namespace and output.is_relative_to(namespace) and not output.exists(),
                'fresh C resource-batch-controls child required')
    cli_require(args.baseline_sha256 == BASELINE_SHA256 and base.is_file()
                and base.is_relative_to(work) and cli_pin(base)['sha256'] == BASELINE_SHA256,
                'exact named external baseline pin required')
    baseline = json.loads(base.read_text())
    cli_require(baseline.get('schema') == 'troop_dds_private_batch_prototype_baseline/1'
                and type(baseline.get('inputs')) is dict and baseline['inputs'], 'baseline schema/input inventory differs')
    before = {str(cli_path(__file__)): cli_pin(cli_path(__file__)), str(base): cli_pin(base)}
    declared = {os.path.normcase(str(cli_path(p))): value for p, value in baseline['inputs'].items()}
    cli_require(len(declared) == len(baseline['inputs']), 'duplicate baseline input path')
    cli_require(previous.is_relative_to(work) and previous.is_dir(), 'named previous-source scope differs')
    for name, expected in PREVIOUS_PINS.items():
        path = previous / name
        cli_require(declared.get(os.path.normcase(str(path))) == expected and path.is_file()
                    and cli_pin(path)['sha256'] == expected, 'exact original reviewed previous-source pin/path differs')
    for raw, expected in baseline['inputs'].items():
        path = cli_path(raw)
        cli_require(path.is_file() and path.is_relative_to(work) and not path.is_relative_to(output)
                    and not output.is_relative_to(path), 'external baseline input namespace/overlap differs')
        value = cli_pin(path)
        cli_require(value['sha256'] == expected, 'external baseline input bytes differ')
        before[str(path)] = value
    for path in source.iterdir():
        if path.is_file():
            path = cli_path(path)
            cli_require(not path.is_relative_to(output) and not output.is_relative_to(path), 'output/source overlap')
            before[str(path)] = cli_pin(path)
    cli_require(not source.is_relative_to(output) and not output.is_relative_to(source)
                and not previous.is_relative_to(output) and not output.is_relative_to(previous), 'output/input overlap')
    args.source_dir, args.work_root, args.baseline, args.previous_source, args.out = source, work, base, previous, output
    return before, baseline


class Controls(unittest.TestCase):
    counter = 0

    def fresh(self):
        type(self).counter += 1
        folder = OUTPUT / ('case-' + str(self.counter).zfill(3))
        folder.mkdir()
        return folder

    def state(self, configured=None):
        return {'recipe': {'schema': producer.BATCH_RECIPE_SCHEMA, 'diskPolicy': configured or support.policy(),
                           'maximumBlocksPerStage': 65536}}

    def scoped(self, configured=None, stage=0, role='mask', requests=8, batches=4):
        root = self.fresh()
        api = support.VolumeDouble()
        ledger = resource.BatchLedger(root, configured or support.policy(), support.BINDINGS, api)
        ledger.admit('job_setup_official', 8 * 1024 ** 2, 0, 2, JOB, None)
        cache_path = root / 'jobs' / JOB / 'owned-options.sqlite'
        cache_path.parent.mkdir(parents=True)
        ledger.settle()
        ledger.begin_fit_scope(JOB, stage, role, requests, batches, producer.BUDGETS[stage])
        state = self.state(ledger.policy)
        bound = producer.resource_phase_bounds('fit_stage_open', state, stage=stage)
        ledger.admit('fit_stage_open', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'], JOB, stage)
        ledger.open_mutable_cache(cache_path)
        cache = engine.OptionCache(cache_path, {'manufactured': True}, ledger.policy['cacheMaximumBytes'], ledger.guard_cache_write)
        ledger.settle()
        return ledger, api, cache, cache_path, state

    def admit_batch(self, ledger, state, count=1):
        stage = ledger.stage_scope['stage']
        requests = prior.replay_requests(count, stage, ledger.stage_scope['role'])
        limits = producer.fit_batch_limits(requests)
        batch = {'index': ledger.stage_scope['usedBatches'], 'recordCount': count,
                 'role': ledger.stage_scope['role'], 'requestIdsSHA256': resource.binding_hash([r['id'] for r in requests]),
                 'inputMaximumBytes': limits['maximumInputBytes'], 'outputMaximumBytes': limits['maximumOutputBytes']}
        bound = producer.resource_phase_bounds('fit_batch', state, stage=stage, batch=batch)
        ledger.admit('fit_batch', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'], JOB, stage, batch)
        return requests, batch

    def close_scope(self, ledger, state, cache):
        stage = ledger.stage_scope['stage']
        bound = producer.resource_phase_bounds('fit_stage_close', state, stage=stage)
        ledger.admit('fit_stage_close', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'], JOB, stage)
        cache.close()
        ledger.close_mutable_cache()
        ledger.settle()
        ledger.end_fit_scope()

    def test_actual_old_100617926651_stage_red_new_3619679202_batch_green_same96_policy(self):
        configured = {'reserveBytes': 16 * 1024 ** 3, 'temporaryBytes': 335347712,
            'maximumAdditionalBytes': 96 * 1024 ** 3, 'finalizerReserveBytes': 16 * 1024 ** 3,
            'directoryEntryReserveBytes': 1024 ** 2, 'cacheMaximumBytes': 1024 ** 3,
            'controlReserveBytes': 512 * 1024 ** 2}
        job = {'source_sha256': JOB, 'physical_dimensions': [4096, 4080], 'role': 'mask',
               'paired_original_colour_sha256': list('abcdefgh'), 'aliases': []}
        old_state = {'recipe': {'diskPolicy': configured, 'maximumBlocksPerStage': 65536}}
        old_bound = old_producer.resource_phase_bounds('fit', old_state, job, 2)
        old = old_resource.Ledger(self.fresh(), configured, support.BINDINGS,
                                  support.VolumeDouble(free=139440685056))
        self.assertEqual(old.bound(**{'logical': old_bound['logicalBytes'], 'files': old_bound['fileSlots'],
                                      'directories': old_bound['directorySlots']})['allocatedBytes'], 100617926651)
        with self.assertRaisesRegex(ValueError, 'before phase writes'):
            old.admit('fit', old_bound['logicalBytes'], old_bound['fileSlots'], old_bound['directorySlots'], JOB, 2)
        self.assertEqual(set(p.name for p in old.root.iterdir()), {'RESOURCE_LEDGER.jsonl'})
        old.finish(False)
        ledger = resource.BatchLedger(self.fresh(), configured, support.BINDINGS,
                                      support.VolumeDouble(free=139440685056))
        ledger.begin_fit_scope(JOB, 2, 'mask', 524288, 2048, producer.BUDGETS[2])
        #No real 1GiB DB: positive-owned empty mutable declaration is the named boundary here.
        opening = producer.resource_phase_bounds('fit_stage_open', self.state(configured), stage=2)
        ledger.admit('fit_stage_open', opening['logicalBytes'], opening['fileSlots'], opening['directorySlots'], JOB, 2)
        ledger.open_mutable_cache(ledger.root / 'jobs' / JOB / 'owned-options.sqlite')
        ledger.settle()
        requests = prior.replay_requests(256, 2, 'mask')
        limits = producer.fit_batch_limits(requests)
        batch = {'index': 0, 'recordCount': 256, 'role': 'mask',
                 'requestIdsSHA256': resource.binding_hash([r['id'] for r in requests]),
                 'inputMaximumBytes': limits['maximumInputBytes'], 'outputMaximumBytes': limits['maximumOutputBytes']}
        bound = producer.resource_phase_bounds('fit_batch', self.state(configured), stage=2, batch=batch)
        self.assertEqual(ledger.bound(bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'])['allocatedBytes'], 3619679202)
        ledger.admit('fit_batch', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'], JOB, 2, batch)
        ledger.finish(False)  #Admission is not a completion proof.

    def test_scope_is_not_write_permission_and_no_generic_or_overlapping_lease(self):
        ledger, api, cache, path, state = self.scoped()
        with self.assertRaisesRegex(ValueError, 'Cache mutation requires'):
            cache.put('late', {'value': 'must not write'})
        self.assertIsNone(cache.get('late'))
        for phase in ('checkpoint', 'fit', 'frame_gate', 'page_publish'):
            with self.subTest(phase=phase), self.assertRaises(ValueError):
                ledger.admit(phase, 1, 1, job=JOB, stage=0)
        with self.assertRaises(ValueError):
            ledger.begin_fit_scope(JOB, 0, 'mask', 8, 4, producer.BUDGETS[0])
        self.admit_batch(ledger, state)
        with self.assertRaises(ValueError):
            self.admit_batch(ledger, state)
        ledger.settle()
        self.close_scope(ledger, state, cache)
        ledger.finish(True)

    def test_constructor_and_close_need_admitted_scope_leases(self):
        ledger, api, cache, path, state = self.scoped()
        with self.assertRaises(ValueError):
            engine.OptionCache(path, {'manufactured': True}, ledger.policy['cacheMaximumBytes'], ledger.guard_cache_write)
        self.assertEqual(cache.get('absent'), None)
        self.close_scope(ledger, state, cache)
        ledger.finish(True)

    def test_mutable_cache_interlease_drift_refused_before_new_admission(self):
        ledger, api, cache, path, state = self.scoped()
        #A deliberate fresh-owned metadata/length change; no real corpus input changes.
        with path.open('ab') as stream:
            stream.write(b'changed outside lease')
        with self.assertRaisesRegex(ValueError, 'changed between admitted leases'):
            self.admit_batch(ledger, state)
        self.assertIsNone(ledger.active)
        cache.connection.close()
        ledger.finish(False)

    def test_current_free_and_cumulative_quota_refuse_each_batch_before_writes(self):
        for reason in ('free', 'quota'):
            ledger, api, cache, path, state = self.scoped()
            self.admit_batch(ledger, state)
            cache.put('first', {'options': [], 'provenance': {'retained': True}})
            ledger.settle()
            if reason == 'free':
                api.free_bytes = ledger.policy['reserveBytes'] + ledger.policy['controlReserveBytes']
            else:
                native_allocation = api.allocated
                api.allocated = lambda target: (64 * 1024 ** 3 if target.name == 'RESOURCE_LEDGER.jsonl'
                                                else native_allocation(target))
            before_files = set(ledger.root.rglob('*'))
            with self.assertRaisesRegex(ValueError, 'before phase writes'):
                self.admit_batch(ledger, state)
            self.assertEqual(set(ledger.root.rglob('*')), before_files)
            cache.connection.close()
            ledger.finish(False)

    def test_foreign_free_loss_during_active_batch_refuses_before_sqlite_put(self):
        ledger, api, cache, path, state = self.scoped()
        self.admit_batch(ledger, state)
        api.free_bytes = ledger.policy['reserveBytes'] + ledger.active['reservedBytes'] + 1
        #The ordinary active observation still has the reserve; next mutation
        #must additionally reserve main growth/journal before the SQL executes.
        ledger.check()
        with self.assertRaisesRegex(ValueError, 'Next owned write'):
            cache.put('must-not-exist', {'value': 'refused before write'})
        self.assertIsNone(cache.get('must-not-exist'))
        cache.connection.close()
        ledger.finish(False)

    def test_batch_context_order_role_counts_source_sha_and_scope_refusals(self):
        for change in ('index', 'role', 'count', 'hash', 'field', 'job', 'stage'):
            ledger, api, cache, path, state = self.scoped(requests=1, batches=1)
            stage = 0
            request = prior.replay_requests(1, 0, 'mask')
            limits = producer.fit_batch_limits(request)
            batch = {'index': 0, 'recordCount': 1, 'role': 'mask', 'requestIdsSHA256': 'b' * 64,
                     'inputMaximumBytes': limits['maximumInputBytes'], 'outputMaximumBytes': limits['maximumOutputBytes']}
            job = JOB
            if change == 'index': batch['index'] = 1
            elif change == 'role': batch['role'] = 'colour'
            elif change == 'count': batch['recordCount'] = 2
            elif change == 'hash': batch['requestIdsSHA256'] = 'not a hash'
            elif change == 'field': batch['extra'] = True
            elif change == 'job': job = 'c' * 64
            elif change == 'stage': stage = 1
            bound = producer.resource_phase_bounds('fit_batch', state, stage=0, batch=batch)
            with self.subTest(change=change), self.assertRaises(ValueError):
                ledger.admit('fit_batch', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'], job, stage, batch)
            self.close_scope(ledger, state, cache)
            ledger.finish(True)

    def test_actual_adapter_two_sealed_batches_cache_put_before_settle_exact_bytes(self):
        ledger, api, cache, path, state = self.scoped()
        fitter = prior.private_replay_fitter(self.fresh())
        fitter.folder = ledger.root / 'fit-batches'
        fitter.resource_ledger, fitter.resource_module, fitter.resource_state = ledger, resource, state
        seen = {}
        child_double = prior.NoFitThroughputControls()._replay_child(fitter, seen)
        for index in range(2):
            requests = prior.replay_requests(2, 0, 'mask')
            for row in requests: row['id'] = format(int(row['id'], 16) + index * 2, '064x')
            with patch.object(producer.subprocess, 'Popen', side_effect=child_double) as child:
                rows = fitter.fit_batch(requests)
            self.assertEqual(child.call_count, 1)
            self.assertEqual(ledger.active['phase'], 'fit_batch')
            self.assertEqual(ledger.active['batch']['index'], index)
            self.assertEqual(ledger.active['batch']['requestIdsSHA256'], resource.binding_hash([r['id'] for r in requests]))
            for row in rows:
                cache.put(row['id'], {'options': row['options'], 'provenance': row['provenance']})
                for key in ('input', 'output', 'receipt'):
                    trace = row['provenance'][key]
                    self.assertFalse((ledger.root / trace['source']).exists())
                    manifest, raw = resource.read_container(ledger.root / trace['storage']['source'], trace['storage'],
                                                            ledger.bindings, 2 * 64 * 1024 ** 2)
                    self.assertEqual(manifest['leaseId'], ledger.active['leaseId'])
                    self.assertEqual(hashlib.sha256(raw[trace['storage']['member']]).hexdigest(), trace['sha256'])
            fitter.complete_batch()
            self.assertIsNone(ledger.active)
            self.assertEqual(ledger.stage_scope['usedBatches'], index + 1)
            self.assertEqual(len(list(ledger.root.rglob('traces.zip'))), index + 1)
            self.assertIsNone(ledger.inventory[resource.relative(ledger.root, path)]['sha256'])
        with patch.object(resource, 'raw_hash', wraps=resource.raw_hash) as hashes:
            self.close_scope(ledger, state, cache)
            self.assertEqual(sum(call.args[0] == path for call in hashes.call_args_list), 1)
        self.assertEqual(ledger.inventory[resource.relative(ledger.root, path)]['sha256'], file_hash(path))
        result = ledger.finish(True)
        self.assertEqual((result['completedFitScopes'], result['settledFitBatches']), (1, 2))
        event = resource.parse(ledger.path.read_bytes().splitlines()[-1])
        self.assertEqual(event['schema'], 'troop_dds_allocated_batch_complete/1')
        self.assertIsNone(event['activeStageScopeId'])
        REPLAY_EVIDENCE.append({'root': str(ledger.root), 'ledger': result, 'job': JOB, 'stateRecipe': state['recipe'],
                                'fitterBinding': fitter.identity})

    def test_actual_engine_finishes_after_all_puts_and_old_selection_requests_unchanged(self):
        for role, count in (('colour', 257), ('mask', 256)):
            results = []
            for module in (old_engine, engine):
                folder = self.fresh()
                original = prior.np.full((4, count * 4, 4), [33, 33, 33, 255], dtype=prior.np.uint8)
                for i in range(count): original[0, i * 4, :2] = (33 + i % 128, 33 + i // 128)
                selection = module.Selection(original, role, prior.np)
                alphas = ([prior.np.full((4, count * 4), v, dtype=prior.np.uint8) for v in (255, 128, 255)]
                          if role == 'mask' else [])
                calls, finish_order = [], []
                options = [{'payloadHex': prior.payload(value=v).hex(), 'mode': 4, 'rotation': 0, 'indexSelector': 0}
                           for v in (100, 33, 0)]
                cache = module.OptionCache(folder / 'cache.sqlite', {'manufactured': role})
                class Replay:
                    identity = {'kind': 'manufactured-no-fit'}
                    def fit_batch(self, requests):
                        calls.append(copy.deepcopy(requests))
                        return [{'id': r['id'], 'options': copy.deepcopy(options)} for r in requests]
                    def complete_batch(self):
                        finish_order.append([cache.get(r['id']) is not None for r in calls[-1]])
                result = module.fit_residual(selection, [(i, 0) for i in range(count)], alphas, producer.BUDGETS[0],
                    Replay(), prior.codec, cache, 'shared-manufactured-context',
                    lambda body: prior.codec.decode(body)[::-1].copy(), count, 60)
                values = {r['id']: cache.get(r['id']) for call in calls for r in call}
                cache.close()
                results.append((selection, calls, values, result, finish_order))
            a, b = results
            self.assertEqual(a[1], b[1])
            self.assertEqual(a[2], b[2])
            self.assertEqual(a[0].options, b[0].options)
            self.assertTrue(prior.np.array_equal(a[0].pixels, b[0].pixels))
            for key in ('blocksAttempted', 'selectionImprovements', 'completeFrameProof'):
                self.assertEqual(a[3][key], b[3][key])
            self.assertEqual(a[4], [])
            self.assertEqual(len(b[4]), len(b[1]))
            self.assertTrue(all(all(row) for row in b[4]))

    def test_full_page_publish_remains_independent_large_bound_and_can_refuse(self):
        configured = support.policy()
        configured.update(maximumAdditionalBytes=96 * 1024 ** 3, finalizerReserveBytes=16 * 1024 ** 3,
                          reserveBytes=16 * 1024 ** 3, cacheMaximumBytes=1024 ** 3, temporaryBytes=335347712)
        state = self.state(configured)
        job = {'physical_dimensions': [4096, 4080], 'role': 'mask', 'paired_original_colour_sha256': list('abcdefgh'),
               'aliases': [{'context': {'frameContext': {'rowCount': 0}}}] * 9}
        bound = producer.resource_phase_bounds('page_publish', state, job, None)
        ledger = resource.BatchLedger(self.fresh(), configured, support.BINDINGS,
                                      support.VolumeDouble(free=20 * 1024 ** 3))
        with self.assertRaisesRegex(ValueError, 'before phase writes'):
            ledger.admit('page_publish', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'], JOB, None)
        ledger.finish(False)
        self.assertFalse((ledger.root / 'mapping.json').exists())

    def test_failed_cache_put_preserves_first_error_and_no_pass_scope_or_footer(self):
        ledger, api, cache, path, state = self.scoped()
        self.admit_batch(ledger, state)
        original = ValueError('original cache stage failure')
        state = {'resource_ledger': ledger}
        def failed_stage():
            try:
                raise original
            except BaseException as cause:
                producer.close_job_cache(state, cache, cause)
                raise
        with self.assertRaisesRegex(ValueError, 'original cache stage failure') as caught:
            failed_stage()
        self.assertIs(caught.exception, original)
        self.assertEqual(state['resource_cleanup_errors'][0]['scope'], 'mutable_close')
        #Failed stage never acquires the closure/completion authority of a success.
        with self.assertRaisesRegex(ValueError, 'every fit scope closed'):
            ledger.finish(True)
        ledger.finish(False)
        event = resource.parse(ledger.path.read_bytes().splitlines()[-1])
        self.assertFalse(event['passed'])
        self.assertEqual(event['activeStageScopeId'], ledger.stage_scope['stageScopeId'])

    def test_unchanged_quality_native_functions_and_fit_call_contract(self):
        def declared(path):
            return {node.name: node for node in ast.parse(path.read_text()).body
                    if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        old = declared(args.previous_source / 'corpus_producer.py')
        new = declared(Path(producer.__file__))
        changed = {'resource_phase_bounds', 'close_job_cache', 'FastFitter', 'preflight', 'repair_job', 'run'}
        #Only the reviewed publication argument and forwarding keyword may differ.
        normalized_admit = copy.deepcopy(new['admit_phase'])
        original_admit = old['admit_phase']
        self.assertEqual(len(normalized_admit.args.args), len(original_admit.args.args) + 1)
        self.assertEqual(ast.dump(normalized_admit.args.args[-1]), ast.dump(ast.arg(arg='publication')))
        self.assertEqual(len(normalized_admit.args.defaults), len(original_admit.args.defaults) + 1)
        self.assertEqual(ast.dump(normalized_admit.args.defaults[-1]), ast.dump(ast.Constant(value=None)))
        normalized_admit.args.args.pop()
        normalized_admit.args.defaults.pop()
        def bound_calls(node):
            return [call for call in ast.walk(node) if isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Name) and call.func.id == 'resource_phase_bounds']
        current_calls, original_calls = bound_calls(normalized_admit), bound_calls(original_admit)
        self.assertEqual(len(current_calls), 1)
        self.assertEqual(len(original_calls), 1)
        self.assertEqual(len(current_calls[0].keywords), len(original_calls[0].keywords) + 1)
        self.assertEqual(ast.dump(current_calls[0].keywords[-1]),
                         ast.dump(ast.keyword(arg='publication', value=ast.Name(id='publication', ctx=ast.Load()))))
        current_calls[0].keywords.pop()
        for name in old.keys() - changed:
            actual = normalized_admit if name == 'admit_phase' else new[name]
            self.assertEqual(ast.dump(old[name]), ast.dump(actual), name)
        def fit_calls(node):
            return [ast.dump(call) for call in ast.walk(node) if isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Attribute) and call.func.attr == 'fit_residual']
        self.assertEqual(fit_calls(old['repair_job']), fit_calls(new['repair_job']))
        original_engine = declared(args.previous_source / 'corpus_engine.py')
        new_engine = declared(Path(engine.__file__))
        for name in original_engine.keys() - {'OptionCache', 'fit_residual'}:
            self.assertEqual(ast.dump(original_engine[name]), ast.dump(new_engine[name]), name)
        #The entire selection/scoring/native-header logic is unchanged, not a mirrored gate.
        self.assertEqual(producer.BUDGETS, old_producer.BUDGETS)

    def test_canonical_scope_budget_types_and_pass_completion_cannot_be_forged(self):
        for change in ('bool', 'different', 'extra'):
            ledger = resource.BatchLedger(self.fresh(), support.policy(), support.BINDINGS, support.VolumeDouble())
            budget = copy.deepcopy(producer.BUDGETS[0])
            if change == 'bool': budget['starts'] = True
            elif change == 'different': budget = copy.deepcopy(producer.BUDGETS[1])
            else: budget['extra'] = 1
            with self.subTest(change=change), self.assertRaises(ValueError):
                ledger.begin_fit_scope(JOB, 0, 'mask', 8, 4, budget)
            ledger.finish(False)
        ledger, api, cache, path, state = self.scoped()
        with self.assertRaises(ValueError): ledger.finish(True)
        with self.assertRaises(ValueError): ledger.end_fit_scope()
        self.close_scope(ledger, state, cache)
        ledger.finish(True)

    def test_refused_close_admission_keeps_stage_cause_and_closes_actual_sqlite_handle(self):
        ledger, api, cache, path, state = self.scoped()
        api.free_bytes = ledger.policy['reserveBytes'] + ledger.policy['finalizerReserveBytes'] + ledger.policy['controlReserveBytes']
        bound = producer.resource_phase_bounds('fit_stage_close', state, stage=0)
        with self.assertRaisesRegex(ValueError, 'before phase writes') as failure:
            ledger.admit('fit_stage_close', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'], JOB, 0)
        state['resource_ledger'] = ledger
        producer.close_job_cache(state, cache, failure.exception)
        with self.assertRaises(Exception) as closed:
            cache.get('anything')
        self.assertIn('closed database', str(closed.exception))
        self.assertEqual(state['resource_cleanup_errors'][0]['scope'], 'cache.close')
        ledger.finish(False)

    def test_guard_and_connection_cleanup_faults_keep_first_and_separate_bounded_secondary(self):
        cache = engine.OptionCache.__new__(engine.OptionCache)
        first = OSError('guard failure')
        cache.resource_guard = lambda: (_ for _ in ()).throw(first)
        cache.connection = types.SimpleNamespace(close=lambda: (_ for _ in ()).throw(RuntimeError('connection cleanup failure')))
        state = {'resource_ledger': types.SimpleNamespace(mutable={})}
        stage_error = ValueError('original stage failure')
        producer.close_job_cache(state, cache, stage_error)
        self.assertEqual([r['scope'] for r in state['resource_cleanup_errors']], ['cache.close', 'cache.connection.close'])
        self.assertEqual(state['resource_cleanup_errors'][0]['error'], 'guard failure')
        self.assertEqual(state['resource_cleanup_errors'][1]['error'], 'connection cleanup failure')
        with self.assertRaises(OSError) as caught:
            producer.close_job_cache({'resource_ledger': types.SimpleNamespace(mutable={})}, cache, None)
        self.assertIs(caught.exception, first)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--previous-source', type=Path, required=True)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--baseline-sha256', required=True)
    parser.add_argument('--work-root', type=Path, required=True)
    args = parser.parse_args()
    CLI_INPUTS, baseline = portable_inputs(args)
    support = load(args.source_dir / 'corpus_resource_checks.py', 'private_batch_controls_support')
    INPUTS = support.before_import(args.previous_source / 'corpus_resource.py')
    for path, value in CLI_INPUTS.items():
        cli_require(cli_pin(Path(path)) == value, 'input drift before owned/decoder imports')
        INPUTS[path] = value
    sys.path.insert(0, str(args.source_dir))
    import corpus_resource as resource
    import corpus_producer as producer
    import corpus_engine as engine
    import corpus_producer_checks as prior
    old_resource = load(args.previous_source / 'corpus_resource.py', 'preserved_whole_stage_resource')
    old_producer = load(args.previous_source / 'corpus_producer.py', 'preserved_whole_stage_producer')
    old_engine = load(args.previous_source / 'corpus_engine.py', 'preserved_whole_stage_engine')
    for module in (resource, producer, engine, prior):
        cli_require(cli_path(module.__file__).parent == args.source_dir, 'imported owned module path differs')
    OUTPUT = resource.safe(args.out)
    OUTPUT.mkdir(parents=True)
    JOB, REPLAY_EVIDENCE = 'a' * 64, []
    with (OUTPUT / 'controls.log').open('x', encoding='utf-8') as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    AFTER = {path: {'sha256': file_hash(path), 'bytes': Path(path).stat().st_size} for path in INPUTS}
    report = {'schema': 'troop_dds_private_perbatch_producer_controls/1', 'passed': result.wasSuccessful() and INPUTS == AFTER,
        'checks': result.testsRun, 'failed': len(result.failures), 'errors': len(result.errors),
        'inputsBefore': INPUTS, 'inputsAfter': AFTER, 'sourceAndDependencyIdentitiesStable': INPUTS == AFTER,
        'replayEvidence': REPLAY_EVIDENCE, 'actualFitterInvoked': False, 'encoderInvoked': False,
        'actualAtlasRead': False, 'DWritten': False, 'workerBoundary': 'Popen double manufactures legal byte protocol; no process launched',
        'allocationBoundary': 'Explicit VolumeDouble only; no filesystem free-space claim',
        'productionChanged': False, 'historicalFailuresPreserved': True, 'logSHA256': file_hash(OUTPUT / 'controls.log'),
        'portableCLI': {'schema': 'troop_dds_explicit_portable_test_cli/1', 'runner': str(cli_path(__file__)),
            'optimize': sys.flags.optimize,
            'sourceDir': str(args.source_dir), 'baseline': str(args.baseline), 'baselineSHA256': BASELINE_SHA256,
            'previousSource': str(args.previous_source), 'previousPins': PREVIOUS_PINS,
            'workRoot': str(args.work_root), 'out': str(OUTPUT), 'argv': sys.argv,
            'actualGitExport': False, 'acceptance': 'normal-layout private source-copy controls'}}
    (OUTPUT / 'receipt.json').write_bytes(resource.json_bytes(report))
    print(json.dumps({k: report[k] for k in ('passed', 'checks', 'failed', 'errors', 'sourceAndDependencyIdentitiesStable')}))
    raise SystemExit(0 if report['passed'] else 1)
