"""Bounded resource/proof controls. No real fitter, encoder, DDS page or game.

Actual producer adapter execution uses a named Popen double over manufactured
worker records. File allocation uses an explicit volume double except the one
read-only Windows metadata control. All outputs remain fresh private evidence.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import types
import unittest
from unittest.mock import patch
import zipfile

SOURCE_NAMES = ('corpus_resource_checks.py', 'corpus_resource.py', 'corpus_producer.py', 'corpus_engine.py',
                'corpus_producer_checks.py', 'block_codec.py', 'block_select.py', 'quality.py', 'pipeline.py')


def file_hash(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def before_import(previous_resource):
    # Capture executed owned bytes before any owned module or decoder import.
    paths = [Path(__file__).with_name(name) for name in SOURCE_NAMES]
    paths.append(previous_resource)
    result = {str(p.absolute()): {'sha256': file_hash(p), 'bytes': p.stat().st_size} for p in paths}
    for name in ('numpy', 'PIL', 'numpy.libs', 'pillow.libs'):
        roots = [Path(p) / name for p in sys.path if p and (Path(p) / name).is_dir()]
        for root in roots[:1]:
            for path in root.rglob('*'):
                if path.is_file() and path.suffix.lower() in ('.py', '.pyc', '.pyd', '.dll'):
                    result[str(path.absolute())] = {'sha256': file_hash(path), 'bytes': path.stat().st_size}
    for path in (Path(sys.executable), Path(sys.base_prefix) / ('python' + str(sys.version_info.major)
                                                              + str(sys.version_info.minor) + '.dll')):
        if path.exists():
            result[str(path.absolute())] = {'sha256': file_hash(path), 'bytes': path.stat().st_size}
    #SQLite/ctypes BCL bodies and native dependencies are captured before owned imports.
    for root in (Path(sys.base_prefix) / 'DLLs', Path(sys.base_prefix) / 'Lib/sqlite3',
                 Path(sys.base_prefix) / 'Lib/ctypes'):
        for path in root.rglob('*'):
            if path.is_file() and path.suffix.lower() in ('.py', '.pyd', '.dll'):
                result[str(path.absolute())] = {'sha256': file_hash(path), 'bytes': path.stat().st_size}
    return result


class VolumeDouble:
    def __init__(self, unit=1024 ** 2, free=64 * 1024 ** 3):
        self.allocation_unit, self.free_bytes, self.extra_allocation = unit, free, 0
    def unit(self, unused):
        return self.allocation_unit
    def free(self, unused):
        return self.free_bytes
    def allocated(self, path):
        return ((path.stat().st_size + self.allocation_unit - 1) // self.allocation_unit
                * self.allocation_unit + self.extra_allocation)


def policy(unit=1024 ** 2):
    return {'reserveBytes': 1024 ** 3, 'temporaryBytes': 128 * 1024 ** 2,
            'maximumAdditionalBytes': 32 * 1024 ** 3, 'finalizerReserveBytes': 1024 ** 3,
            'directoryEntryReserveBytes': unit, 'cacheMaximumBytes': 65536,
            'controlReserveBytes': 512 * 1024 ** 2}


BINDINGS = {'sourceCommit': '1' * 40, 'recipeSHA256': '2' * 64,
            'sourceBindingsSHA256': '3' * 64, 'fitterBindingSHA256': '4' * 64}


class ResourceControls(unittest.TestCase):
    counter = 0

    def fresh(self):
        type(self).counter += 1
        folder = OUTPUT / ('case-' + str(self.counter).zfill(3))
        folder.mkdir()
        return folder

    def ledger(self, folder=None, api=None, configured=None):
        return resource.Ledger(folder or self.fresh(), configured or policy(), BINDINGS, api or VolumeDouble())

    def batch(self, ledger, stage=0):
        ledger.admit('fit', 32 * 1024 ** 2, 10, 2, 'a' * 64, stage)
        folder = ledger.root / 'fit-batches' / 'batch-000000'
        folder.mkdir(parents=True)
        values = {'input.jsonl': b'original input\n', 'output.jsonl': b'header\nrecord\ncomplete footer\n',
                  'receipt.json': b'{"completePageProof":false}\n', 'worker.log': b'closed summary\n'}
        for name, data in values.items():
            (folder / name).write_bytes(data)
        expected = {name: {'source': resource.relative(ledger.root, folder / name), 'bytes': len(data),
                           'sha256': hashlib.sha256(data).hexdigest()} for name, data in values.items()}
        return folder, values, expected, {name: len(data) for name, data in values.items()}

    def sealed(self):
        ledger = self.ledger()
        folder, values, expected, caps = self.batch(ledger)
        traces = resource.seal_batch(ledger.root, folder, ledger, caps, expected)
        return ledger, folder, values, traces['input']['storage']

    def test_cluster_and_entry_upper_bound_is_independent_integer_math(self):
        unit = 1024 ** 2
        value = resource.upper_bound(17, 3, 2, unit, unit)
        self.assertEqual(value['allocatedBytes'], 17 + 3 * (unit - 1) + 5 * unit)
        for bad in (True, -1, 1.0):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                resource.upper_bound(bad, 3, 2, unit, unit)

    def test_policy_strict_keys_units_cache_control_and_boolean_refusals(self):
        resource.validate_policy(policy(), 1024 ** 2)
        for key in policy():
            for value in (True, -1, 1.5):
                row = policy(); row[key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    resource.validate_policy(row, 1024 ** 2)
        for changed in (dict(policy(), other=1), {k: v for k, v in policy().items() if k != 'cacheMaximumBytes'},
                        dict(policy(), directoryEntryReserveBytes=4096)):
            with self.assertRaises(ValueError):
                resource.validate_policy(changed, 1024 ** 2)

    def test_nonempty_tree_and_hardlink_foreign_alias_refused(self):
        folder = self.fresh(); (folder / 'foreign').write_bytes(b'old')
        with self.assertRaisesRegex(ValueError, 'Fresh empty'):
            self.ledger(folder)
        ledger = self.ledger()
        source = self.fresh() / 'source'; source.write_bytes(b'not-owned')
        os.link(source, ledger.root / 'borrowed')
        with self.assertRaisesRegex(ValueError, 'alias differs'):
            ledger.admit('checkpoint', 65536, 1)
        self.assertEqual(source.read_bytes(), b'not-owned')

    def test_no_implicit_allocation_query_fallback(self):
        api = VolumeDouble(); ledger = self.ledger(api=api)
        (ledger.root / 'owned').write_bytes(b'x')
        with patch.object(api, 'allocated', side_effect=OSError('allocation query unavailable')), self.assertRaises(OSError):
            ledger.admit('checkpoint', 65536, 1)

    def test_quota_refusal_is_before_phase_file_creation_and_keeps_red_footer(self):
        configured = policy(); configured['maximumAdditionalBytes'] = 2 * 1024 ** 3
        ledger = self.ledger(configured=configured)
        with self.assertRaisesRegex(ValueError, 'before phase writes'):
            ledger.admit('fit', 1024 ** 3, 10, 1, 'a' * 64, 0)
        self.assertEqual({p.name for p in ledger.root.iterdir()}, {'RESOURCE_LEDGER.jsonl'})
        bound = ledger.finish(False)
        events = [resource.parse(v) for v in ledger.path.read_bytes().splitlines()]
        self.assertEqual(events[-2]['event'], 'refuse')
        self.assertFalse(events[-1]['passed'])
        self.assertEqual(bound['sha256'], file_hash(ledger.path))

    def test_current_free_is_rechecked_not_stale_and_overlap_refused(self):
        api = VolumeDouble(); ledger = self.ledger(api=api)
        ledger.admit('checkpoint', 8 * 1024 ** 2, 1)
        with self.assertRaisesRegex(ValueError, 'serial'):
            ledger.admit('checkpoint', 8 * 1024 ** 2, 1)
        ledger.settle()
        api.free_bytes = 1024 ** 3
        with self.assertRaisesRegex(ValueError, 'before phase writes'):
            ledger.admit('checkpoint', 8 * 1024 ** 2, 1)

    def test_observed_actual_allocation_and_floor_both_charge_and_exhaustion(self):
        api = VolumeDouble(); ledger = self.ledger(api=api)
        ledger.admit('checkpoint', 8 * 1024 ** 2, 2)
        (ledger.root / 'small').write_bytes(b'x')
        api.extra_allocation = 64 * 1024 ** 2
        with self.assertRaisesRegex(ValueError, 'observed bound'):
            ledger.settle()
        self.assertTrue((ledger.root / 'small').exists())
        ledger.finish(False)

    def test_next_write_must_fit_before_zip_is_created(self):
        ledger = self.ledger()
        folder, values, expected, caps = self.batch(ledger)
        ledger.active['upperBound']['logicalBytes'] = 1
        with self.assertRaisesRegex(ValueError, 'observed bound'):
            resource.seal_batch(ledger.root, folder, ledger, caps, expected)
        self.assertFalse((folder / 'traces.zip').exists())
        self.assertTrue(all((folder / name).is_file() for name in resource.MEMBERS))

    def test_stored_exact_bytes_raw_removed_only_after_complete_verification(self):
        ledger, folder, values, descriptor = self.sealed()
        self.assertEqual({p.name for p in folder.iterdir()}, {'traces.zip'})
        manifest, recovered = resource.read_container(folder / 'traces.zip', descriptor, ledger.bindings, 65536)
        self.assertEqual(recovered, values)
        self.assertEqual(manifest['leaseId'], ledger.active['leaseId'])
        ledger.settle(); result = ledger.finish(True)
        self.assertGreaterEqual(result['settledLeases'], 1)

    def test_captured_raw_substitution_prevents_archive_and_cleanup(self):
        ledger = self.ledger(); folder, values, expected, caps = self.batch(ledger)
        (folder / 'output.jsonl').write_bytes(values['output.jsonl'].replace(b'record', b'RECORD'))
        with self.assertRaisesRegex(ValueError, 'validated captured bytes'):
            resource.seal_batch(ledger.root, folder, ledger, caps, expected)
        self.assertEqual({p.name for p in folder.iterdir()}, set(resource.MEMBERS))

    def test_change_after_archive_validation_prevents_any_raw_unlink(self):
        ledger = self.ledger(); folder, values, expected, caps = self.batch(ledger)
        original = resource.read_container
        def change(*args):
            result = original(*args)
            (folder / 'input.jsonl').write_bytes(b'changed input!\n')
            return result
        with patch.object(resource, 'read_container', side_effect=change), self.assertRaisesRegex(ValueError, 'changed before owned cleanup'):
            resource.seal_batch(ledger.root, folder, ledger, caps, expected)
        self.assertTrue(all((folder / name).is_file() for name in resource.MEMBERS))

    def test_no_active_wrong_phase_or_extra_raw_file_can_be_sealed(self):
        ledger = self.ledger(); folder, values, expected, caps = self.batch(ledger)
        for phase in (None, 'frame_gate'):
            original = ledger.active
            ledger.active = None if phase is None else dict(original, phase=phase)
            with self.assertRaises(ValueError):
                resource.seal_batch(ledger.root, folder, ledger, caps, expected)
            ledger.active = original
        (folder / 'extra').write_bytes(b'keep')
        with self.assertRaisesRegex(ValueError, 'four fresh'):
            resource.seal_batch(ledger.root, folder, ledger, caps, expected)

    def test_descriptor_manifest_binding_path_and_expansion_controls(self):
        ledger, folder, values, descriptor = self.sealed()
        for key, value in (('sha256', '0' * 64), ('bytes', descriptor['bytes'] + 1), ('manifestSHA256', '0' * 64),
                           ('member', '../output.jsonl'), ('source', '../traces.zip')):
            changed = dict(descriptor); changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                resource.read_container(folder / 'traces.zip', changed, ledger.bindings, 65536)
        with self.assertRaises(ValueError):
            resource.read_container(folder / 'traces.zip', descriptor, dict(ledger.bindings, ownerNonce='other'), 65536)
        with self.assertRaises(ValueError):
            resource.read_container(folder / 'traces.zip', descriptor, ledger.bindings, 1)

    def test_oversized_outer_container_refused_before_any_hash_or_zip_read(self):
        ledger, folder, values, descriptor = self.sealed()
        changed = dict(descriptor, bytes=1024 ** 4)
        with patch.object(resource, 'raw_hash', side_effect=AssertionError('Must not hash unbounded archive')), \
                patch.object(resource.zipfile, 'ZipFile', side_effect=AssertionError('Must not open unbounded archive')), \
                self.assertRaisesRegex(ValueError, 'Bounded integer'):
            resource.read_container(folder / 'traces.zip', changed, ledger.bindings, 65536)
        #Actual native length matches declaration: historical reader hashes/opens,
        #corrected reader refuses before either operation. No huge/sparse file.
        oversized = self.fresh() / 'malformed.zip'
        oversized.write_bytes(b'x' * 66056)  #raw cap1 +manifest65536 +fixedZIP518 +one.
        exact = dict(descriptor, bytes=66056, sha256=file_hash(oversized))
        with patch.object(previous_resource, 'raw_hash', wraps=previous_resource.raw_hash) as hashes, \
                patch.object(previous_resource.zipfile, 'ZipFile', side_effect=ValueError('Malformed fixture archive')) as opened, \
                self.assertRaisesRegex(ValueError, 'Malformed fixture archive'):
            previous_resource.read_container(oversized, exact, ledger.bindings, 1)
        self.assertEqual(hashes.call_count, 1); self.assertEqual(opened.call_count, 1)
        with patch.object(resource, 'raw_hash', side_effect=AssertionError('No early hash permitted')) as hashes, \
                patch.object(resource.zipfile, 'ZipFile', side_effect=AssertionError('No early ZIP read permitted')) as opened, \
                self.assertRaisesRegex(ValueError, 'Bounded integer'):
            resource.read_container(oversized, exact, ledger.bindings, 1)
        self.assertEqual(hashes.call_count, 0); self.assertEqual(opened.call_count, 0)

    def test_original_stage_and_dual_cleanup_failures_remain_distinct(self):
        def failure(message):
            raise OSError(message)
        for scope in ('mutable_close', 'cache.close'):
            ledger = types.SimpleNamespace(mutable=True, close_mutable_cache=lambda: failure('allocation close failure'))
            cache = types.SimpleNamespace(close=(lambda: failure('cache handle close failure')) if scope == 'cache.close' else lambda: None)
            state = {'resource_ledger': ledger}
            with self.assertRaisesRegex(ValueError, 'original fit failure'):
                try:
                    raise ValueError('original fit failure')
                except BaseException as original:
                    producer.close_job_cache(state, cache, original)
                    raise
            self.assertEqual(state['resource_cleanup_errors'][0]['scope'], scope)
            self.assertEqual(state['resource_cleanup_errors'][0]['type'], 'OSError')
            self.assertIn('close failure', state['resource_cleanup_errors'][0]['error'])
        state = {'resource_ledger': types.SimpleNamespace(mutable=True, close_mutable_cache=lambda: failure('ordinary close failure'))}
        with self.assertRaisesRegex(OSError, 'ordinary close failure'):
            producer.close_job_cache(state, None, None)
        self.assertEqual(state['resource_cleanup_errors'][0]['error'], 'ordinary close failure')
        with self.assertRaisesRegex(OSError, 'raw cleanup remains unchanged'):
            producer.close_job_cache({}, types.SimpleNamespace(close=lambda: failure('raw cleanup remains unchanged')),
                                     ValueError('raw prior error'))

    def test_zip_extra_duplicate_missing_deflate_crc_trailer_all_refused(self):
        ledger, folder, values, descriptor = self.sealed()
        with zipfile.ZipFile(folder / 'traces.zip') as archive:
            entries = [(i.filename, archive.read(i)) for i in archive.infolist()]
        cases = [('extra', entries + [('extra', b'x')], zipfile.ZIP_STORED),
                 ('duplicate', entries + [entries[0]], zipfile.ZIP_STORED),
                 ('missing', entries[:-1], zipfile.ZIP_STORED), ('compressed', entries, zipfile.ZIP_DEFLATED)]
        for name, rows, compression in cases:
            target = self.fresh() / (name + '.zip')
            with zipfile.ZipFile(target, 'x', compression=compression) as archive:
                for member, data in rows:
                    archive.writestr(member, data)
            altered = dict(descriptor, bytes=target.stat().st_size, sha256=file_hash(target))
            with self.subTest(name=name), self.assertRaises(ValueError):
                resource.read_container(target, altered, ledger.bindings, 65536)
        for suffix in ('crc', 'trailer'):
            target = self.fresh() / (suffix + '.zip'); data = bytearray((folder / 'traces.zip').read_bytes())
            if suffix == 'crc':
                index = data.find(values['input.jsonl']); data[index] ^= 1
            else:
                data += b'extra'
            target.write_bytes(data)
            altered = dict(descriptor, bytes=len(data), sha256=file_hash(target))
            with self.subTest(suffix=suffix), self.assertRaises((ValueError, zipfile.BadZipFile)):
                resource.read_container(target, altered, ledger.bindings, 65536)

    def test_incremental_inventory_reconstructs_totals_and_ledger_prefix(self):
        ledger, folder, values, descriptor = self.sealed()
        ledger.settle(); ledger.finish(True)
        files, directories, inventory_sha, offset = {}, set(), None, 0
        raw = ledger.path.read_bytes()
        for line in raw.splitlines(keepends=True):
            event = resource.parse(line)
            if 'observed' in event:
                observed, delta = event['observed'], event['observed']['inventory']
                self.assertEqual(delta['previousInventorySHA256'], inventory_sha)
                for key in delta['removedFiles']:
                    files.pop(key)
                files.update(delta['changedFiles'])
                directories.difference_update(delta['removedDirectories']); directories.update(delta['addedDirectories'])
                inventory_sha = resource.binding_hash({'files': files, 'directories': sorted(directories)})
                self.assertEqual(inventory_sha, delta['inventorySHA256'])
                allocation = sum(max(r['allocatedBytes'], (r['bytes'] + ledger.unit - 1) // ledger.unit * ledger.unit)
                                 for r in files.values())
                self.assertEqual(observed['fileAllocatedBytes'], allocation)
                self.assertEqual(observed['logicalBytes'], sum(v['bytes'] for v in files.values()))
                self.assertEqual(observed['allocatedBytes'], allocation + (len(files) + len(directories)) * ledger.unit)
                self.assertEqual(observed['fileCount'], len(files)); self.assertEqual(observed['directoryCount'], len(directories))
                self.assertEqual(files['RESOURCE_LEDGER.jsonl']['sha256'], hashlib.sha256(raw[:offset]).hexdigest())
                self.assertEqual(files['RESOURCE_LEDGER.jsonl']['bytes'], offset)
            offset += len(line)
        self.assertEqual(event['schema'], 'troop_dds_allocated_stage_complete/1')
        self.assertIsNone(event['activeLease'])

    def test_cached_immutable_hashes_then_complete_rehash_detects_substitution(self):
        ledger = self.ledger(); ledger.admit('checkpoint', 8 * 1024 ** 2, 2)
        target = ledger.root / 'fixed'; target.write_bytes(b'fixed')
        ledger.settle()
        with patch.object(resource, 'raw_hash', wraps=resource.raw_hash) as hashes:
            ledger.admit('checkpoint', 8 * 1024 ** 2, 2); ledger.settle()
            self.assertFalse(any(call.args[0] == target for call in hashes.call_args_list))
            ledger.finish(True)
            self.assertTrue(any(call.args[0] == target for call in hashes.call_args_list))

    def test_sqlite_main_ceiling_is_enforced_without_relaxing_commit_identity(self):
        target = self.fresh() / 'bounded.sqlite'
        cache = engine.OptionCache(target, {'original': 'bound'}, maximum_bytes=65536)
        try:
            cache.put('first', {'value': 'unchanged'})
            self.assertEqual(cache.get('first'), {'value': 'unchanged'})
            self.assertEqual(cache.connection.execute('PRAGMA journal_mode').fetchone()[0], 'delete')
            self.assertEqual(cache.connection.execute('PRAGMA temp_store').fetchone()[0], 2)
            with self.assertRaises(sqlite3.DatabaseError):
                for n in range(100):
                    cache.put(str(n), {'value': str(n) + 'x' * 8192})
            self.assertLessEqual(target.stat().st_size, 65536)
            with self.assertRaisesRegex(ValueError, 'row exceeds'):
                cache.put('oversized', {'value': 'x' * 1024 ** 2})
        finally:
            cache.close()

    def test_phase_plan_all_budgets_context_aliases_and_finalizer_remain_bounded(self):
        state = {'recipe': {'maximumBlocksPerStage': 65536, 'diskPolicy': policy()},
                 'mapping': {'files': []}, 'records': {}, 'baseline': self.fresh(), 'final_frame_visits': 296442}
        job = {'physical_dimensions': [4096, 4096], 'role': 'mask', 'paired_original_colour_sha256': ['a', 'b'],
               'aliases': [{'context': {'frameContext': {'rowCount': 3}}}] * 4}
        bounds = [producer.resource_phase_bounds('fit', state, job, stage) for stage in range(3)]
        self.assertLess(bounds[0]['logicalBytes'], bounds[1]['logicalBytes'])
        self.assertLess(bounds[1]['logicalBytes'], bounds[2]['logicalBytes'])
        self.assertEqual(bounds[2]['fileSlots'], 512 * 5 + 5)
        self.assertEqual(bounds[2]['directorySlots'], 513)
        self.assertGreater(producer.resource_phase_bounds('finalizer', state)['logicalBytes'], 296442 * 16384)
        with self.assertRaises(ValueError):
            producer.resource_phase_bounds('fit', state, job, True)

    def test_actual_producer_adapter_stored_composition_with_named_worker_double(self):
        control = self.fresh()
        fitter = prior_checks.private_replay_fitter(control)
        #Build inputs are outside the positively owned output root, preserving real closure methods.
        root = control / 'owned'; root.mkdir()
        ledger = self.ledger(root)
        fitter.folder = root / 'fit-batches'; fitter.resource_ledger, fitter.resource_module = ledger, resource
        ledger.admit('fit', 32 * 1024 ** 2, 10, 2, 'a' * 64, 0)
        seen = {}
        double = prior_checks.NoFitThroughputControls()._replay_child(fitter, seen)
        with patch.object(producer.subprocess, 'Popen', side_effect=double) as child:
            rows = fitter.fit_batch(prior_checks.replay_requests(2, 0, 'mask'))
        self.assertEqual(child.call_count, 1)
        for row in rows:
            for kind in ('input', 'output', 'receipt'):
                trace = row['provenance'][kind]
                self.assertFalse((root / trace['source']).exists())
                manifest, data = resource.read_container(root / trace['storage']['source'], trace['storage'], ledger.bindings,
                                                          2 * 64 * 1024 ** 2)
                self.assertEqual(trace['sha256'], hashlib.sha256(data[trace['storage']['member']]).hexdigest())
                self.assertEqual(trace['bytes'], len(data[trace['storage']['member']]))
        ledger.settle(); ledger.finish(True)

    def test_actual_adapter_wrong_stage_and_missing_footer_refuse_before_seal(self):
        for missing in (False, True):
            control = self.fresh(); fitter = prior_checks.private_replay_fitter(control)
            root = control / 'owned'; root.mkdir(); ledger = self.ledger(root)
            fitter.folder = root / 'fit-batches'; fitter.resource_ledger, fitter.resource_module = ledger, resource
            ledger.admit('fit', 32 * 1024 ** 2, 10, 2, 'a' * 64, 0 if missing else 1)
            seen = {}; double = prior_checks.NoFitThroughputControls()._replay_child(fitter, seen)
            def incomplete(*args, **kwargs):
                child = double(*args, **kwargs)
                path = seen['result']; path.write_bytes(path.read_bytes().rsplit(b'\n', 2)[0] + b'\n')
                return child
            with patch.object(producer.subprocess, 'Popen', side_effect=incomplete) as child, self.assertRaises(ValueError):
                fitter.fit_batch(prior_checks.replay_requests(2, 0, 'mask'))
            self.assertEqual(child.call_count, int(missing))
            self.assertEqual(list(root.rglob('traces.zip')), [])
            ledger.finish(False)

    def test_mutable_cache_skips_open_hash_then_closes_full_hash_before_settle(self):
        ledger = self.ledger(); job = 'a' * 64
        ledger.admit('fit', 32 * 1024 ** 2, 10, 2, job, 0)
        path = ledger.root / 'jobs' / job / 'owned-options.sqlite'; path.parent.mkdir(parents=True)
        ledger.open_mutable_cache(path)
        cache = engine.OptionCache(path, {'bound': True}, 65536)
        try:
            cache.put('one', {'options': []})
            with patch.object(resource, 'raw_hash', wraps=resource.raw_hash) as hashes:
                ledger.checkpoint()
                self.assertFalse(any(call.args[0] == path for call in hashes.call_args_list))
            active_row = ledger.inventory[resource.relative(ledger.root, path)]
            self.assertIsNone(active_row['sha256'])
            self.assertEqual(active_row['mutableStage']['leaseId'], ledger.active['leaseId'])
            with self.assertRaisesRegex(ValueError, 'must close'):
                ledger.settle()
            with self.assertRaisesRegex(ValueError, 'PASS requires'):
                ledger.finish(True)
        finally:
            cache.close()
        ledger.close_mutable_cache()
        self.assertEqual(ledger.inventory[resource.relative(ledger.root, path)]['sha256'], file_hash(path))
        ledger.settle(); ledger.finish(True)

    def test_mutable_cache_wrong_job_and_ceiling_cannot_be_hidden(self):
        ledger = self.ledger(); ledger.admit('fit', 32 * 1024 ** 2, 10, 2, 'a' * 64, 0)
        for name in ('jobs/' + 'b' * 64 + '/owned-options.sqlite', 'jobs/' + 'a' * 64 + '/foreign'):
            with self.assertRaises(ValueError):
                ledger.open_mutable_cache(ledger.root / name)
        path = ledger.root / 'jobs' / ('a' * 64) / 'owned-options.sqlite'; path.parent.mkdir(parents=True)
        ledger.open_mutable_cache(path); path.write_bytes(b'x' * 65537)
        with self.assertRaisesRegex(ValueError, 'ceiling differs'):
            ledger.checkpoint()

    def test_default_whole_plan_refusal_and_explicit_bounded_mode_admission_are_distinct(self):
        with patch.object(producer.shutil, 'disk_usage', return_value=types.SimpleNamespace(free=64 * 1024 ** 3)):
            with self.assertRaisesRegex(ValueError, 'no output permitted'):
                producer.complete_disk_gate(OUTPUT, {'reserveBytes': 1024 ** 3, 'temporaryBytes': 128 * 1024 ** 2,
                    'maximumAdditionalBytes': 180 * 1024 ** 3},
                    {'maximumAdditionalBytes': 180 * 1024 ** 3, 'peakTemporaryBytes': 128 * 1024 ** 2})
        ledger = self.ledger(); ledger.admit('checkpoint', 8 * 1024 ** 2, 1)
        ledger.settle(); ledger.finish(False)  #Admitted bounded work is not full completion.

    def test_actual_transaction_quota_failure_retains_red_and_never_calls_finalizer(self):
        control = self.fresh(); output = control / 'owned'
        api = VolumeDouble(); baseline = control / 'baseline'; baseline.mkdir()
        job = {'source_sha256': 'a' * 64, 'physical_dimensions': [4, 4], 'role': 'colour',
               'paired_original_colour_sha256': [], 'aliases': []}
        args = types.SimpleNamespace(execute=True, out=output, source_commit=BINDINGS['sourceCommit'],
                                     recipe_sha256=BINDINGS['recipeSHA256'])
        finish = unittest.mock.Mock(side_effect=AssertionError('Final quality must not be reached on RED'))
        state = {'output': output, 'resource_mode': True, 'resource_module': resource, 'allocation_api': api,
                 'recipe': {'resourceMode': resource.MODE, 'diskPolicy': policy(), 'treeMode': 'copy', 'maximumBlocksPerStage': 65536,
                            'sourceBindings': {'controlledFixture': 'f' * 64}},
                 'mapping': {'files': []}, 'records': {}, 'baseline': baseline, 'before': {},
                 'disk_plan': {'schema': 'controlledResourceFixture/1'}, 'final_frame_visits': 0,
                 'plan': {'jobs': [job]}, 'pipeline': types.SimpleNamespace(finish=finish),
                 'fitter': types.SimpleNamespace(identity={'kind': 'namedNonexecutingFixture'})}
        def refuse(job, current, *unused):
            api.free_bytes = 1024 ** 3
            producer.admit_phase(current, 'fit', job, 0)
            raise AssertionError('Lease should refuse before any fit')
        with patch.object(producer, 'preflight', return_value=state), patch.object(producer, 'repair_job', side_effect=refuse), \
                self.assertRaisesRegex(ValueError, 'before phase writes'):
            producer.run(args)
        report = producer.read_json(output / 'CORPUS_RED.json')
        self.assertFalse(report['completeMappingApproved'])
        self.assertEqual(report['resourceMode'], resource.MODE)
        self.assertFalse((output / 'mapping.json').exists()); finish.assert_not_called()
        self.assertFalse(resource.parse((output / 'RESOURCE_LEDGER.jsonl').read_bytes().splitlines()[-1])['passed'])

    def test_actual_transaction_ledger_constructor_failure_retains_original_cause(self):
        output = self.fresh() / 'owned'
        args = types.SimpleNamespace(execute=True, source_commit=BINDINGS['sourceCommit'],
                                     recipe_sha256=BINDINGS['recipeSHA256'])
        state = {'output': output, 'resource_mode': True, 'resource_module': resource, 'allocation_api': VolumeDouble(),
                 'recipe': {'resourceMode': resource.MODE, 'diskPolicy': policy(), 'sourceBindings': {'controlledFixture': 'f' * 64}},
                 'fitter': types.SimpleNamespace(identity={'kind': 'namedNonexecutingFixture'})}
        def broken(root, *unused):
            (root / 'RESOURCE_LEDGER.jsonl').write_bytes(b'{"partial":true}\n')
            raise OSError('injected filesystem ledger header failure')
        with patch.object(producer, 'preflight', return_value=state), patch.object(resource, 'Ledger', side_effect=broken), \
                self.assertRaisesRegex(OSError, 'injected filesystem ledger header failure'):
            producer.run(args)
        red = producer.read_json(output / 'CORPUS_RED.json')
        self.assertEqual(red['error'], 'injected filesystem ledger header failure')
        self.assertIsNone(red['resourceLedger'])
        self.assertIn('did not complete', red['resourceLedgerCloseError'])
        self.assertFalse(red['completeMappingApproved'])
        self.assertEqual((output / 'RESOURCE_LEDGER.jsonl').read_bytes(), b'{"partial":true}\n')

    def test_real_windows_read_only_file_allocation_metadata(self):
        api = resource.WindowsAllocation(); root = self.fresh()
        unit = api.unit(root); ledger = self.ledger(root, api, policy(unit))
        ledger.admit('checkpoint', 8 * 1024 ** 2, 1)
        path = root / 'one-byte'; path.write_bytes(b'x')
        self.assertGreaterEqual(api.allocated(path), 0)
        value = ledger.measure()
        self.assertGreaterEqual(value['fileAllocatedBytes'], unit)
        ledger.settle(); ledger.finish(True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--work-root', required=True, type=Path)
    parser.add_argument('--previous-resource', required=True, type=Path)
    args = parser.parse_args()
    args.previous_resource = args.previous_resource.absolute()
    INPUTS = before_import(args.previous_resource)
    import sqlite3
    import corpus_resource as resource
    import corpus_producer as producer
    import corpus_engine as engine
    import corpus_producer_checks as prior_checks
    resource.safe(args.previous_resource)
    resource.require(file_hash(args.previous_resource) == 'f8a4dc1784efd85f67df7b8ffde304d4c51a7f4ea6430de7e9a651909060ec5b',
                     'Exact preserved freeze2 resource reader required for original RED')
    spec = importlib.util.spec_from_file_location('preserved_freeze2_resource_reader', args.previous_resource)
    previous_resource = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(previous_resource)
    OUTPUT = resource.safe(args.out)
    work_root = resource.safe(args.work_root)
    resource.require(work_root.name == 'bc7-dds-20261012' and work_root.parent.name == '_work',
                     'Explicit isolated work root required for export replay')
    namespace = work_root / 'conversion/resource-controls'
    resource.require(OUTPUT != namespace and OUTPUT.is_relative_to(namespace) and not OUTPUT.exists(),
                     'Fresh resource-controls private child required')
    OUTPUT.mkdir(parents=True)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ResourceControls)
    with (OUTPUT / 'controls.log').open('x', encoding='utf-8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    AFTER = {path: {'sha256': file_hash(path), 'bytes': Path(path).stat().st_size} for path in INPUTS}
    stable = INPUTS == AFTER
    report = {'schema': 'troop_dds_corpus_resource_controls/1', 'passed': result.wasSuccessful() and stable,
              'checks': result.testsRun, 'failed': len(result.failures), 'errors': len(result.errors),
              'sourceAndDependencyIdentitiesStable': stable, 'inputsBefore': INPUTS, 'inputsAfter': AFTER,
              'nativeBoundary': 'Read-only kernel32 filesystem allocation metadata only; other volumes injected.',
              'workerBoundary': 'Named Popen double over manufactured rows executes actual producer adapter; no actual fitter.',
              'actualFitterInvoked': False, 'encoderInvoked': False, 'pageOrCorpusExecuted': False,
              'historicalFailuresPreserved': True, 'logSHA256': file_hash(OUTPUT / 'controls.log')}
    (OUTPUT / 'receipt.json').write_bytes(resource.json_bytes(report))
    print(json.dumps({k: report[k] for k in ('passed', 'checks', 'failed', 'errors', 'sourceAndDependencyIdentitiesStable')}))
    raise SystemExit(0 if report['passed'] else 1)
