"""Pure receipt and pinned-loop controls; no renderer, native bank or process control.

Synthetic files exercise actual receipt gates. Base qualification and committed
source authority are explicit substitutes; these tests cannot qualify native
pixels, performance, resource admission or the actual production bank.
"""
import ast
from contextlib import contextmanager
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / '_work/cataphract-speed-audit-20261029/runtime/speed_tests'
SPEC = importlib.util.spec_from_file_location('speed_continuation_test_subject', HERE / 'continue_speed.py')
subject = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = subject
SPEC.loader.exec_module(subject)
BASE_REF = 'e9210c0c928fecb132ffac1bead78d7116cf19d7'
SPEED_REF = '1' * 40
QUALIFIER_REF = '2' * 40
HISTORICAL_REF = '3' * 40
GUARD_KEY = 'original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'


def save(path, body):
    subject.control.save(path, body)
    return subject.control.pin(path)


def pinned_loop():
    """Extract actual committed functions, without importing Blender modules."""
    prefix = 'runtime/cataphract-low-memory-pilot-20261029/'
    sources = {}
    for name in ['full_driver.py', 'continue_bank.py']:
        sources[name] = subprocess.check_output(
            ['git', '-C', str(ROOT), 'show', BASE_REF + ':' + prefix + name])
    helpers = ast.parse(sources['continue_bank.py'])
    selected = [node for node in helpers.body if isinstance(node, ast.FunctionDef)
                and node.name in ('component_groups', 'slot_for', 'checkpoint_after')]
    if len(selected) != 3:
        raise AssertionError('Pinned control helper domain changed')
    namespace = {}
    exec(compile(ast.Module(body=selected, type_ignores=[]), prefix + 'continue_bank.py', 'exec'), namespace)
    helper = types.SimpleNamespace(**{node.name: namespace[node.name] for node in selected})
    tree = ast.parse(sources['full_driver.py'])
    selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'emit_phase']
    if len(selected) != 1:
        raise AssertionError('Pinned production loop absent')
    namespace = {'control': helper}
    exec(compile(ast.Module(body=selected, type_ignores=[]), prefix + 'full_driver.py', 'exec'), namespace)
    return namespace['emit_phase'], helper


class SyntheticWriter:
    def __init__(self, key, count, events, fail_add=False, fail_flush=False):
        self.key, self.count, self.events = key, count, events
        self.fail_add, self.fail_flush = fail_add, fail_flush
        self.rows, self.flushes = [], 0

    def add(self, slot, packet):
        if self.fail_add:
            raise RuntimeError('Injected writer add failure')
        if slot != self.count:
            raise ValueError('Nonsequential native slot')
        self.rows.append((slot, packet))
        self.events.append(('add', self.key, slot))
        self.count += 1

    def flush(self):
        if self.fail_flush:
            raise RuntimeError('Injected flush failure')
        self.flushes += 1
        self.events.append(('flush', self.key))


class SyntheticCapture:
    def __init__(self, groups, events, omit=None, fail_face=None):
        self.groups, self.events = groups, events
        self.omit, self.fail_face = omit, fail_face
        self.rows, self.returned = [], []

    def snapshot(self, frame):
        self.events.append(('snapshot', frame))

    def batch(self, group, face):
        if self.rows or any(self.returned):
            raise AssertionError('Previous decoded rows/dictionary retained')
        if face == self.fail_face:
            raise RuntimeError('Injected batch failure')
        self.events.append(('batch', face, self.groups.index(group)))
        self.rows.append(face)
        rendered = {key: ((key, face), None, None) for key in group
                    if (key, face) != self.omit}
        self.returned.append(rendered)
        return rendered

    def prepare_group(self, group):
        raise AssertionError('Pinned loop must retain original all-tile residency')

    def release_group(self):
        raise AssertionError('Pinned loop must retain original all-tile residency')


class SyntheticShadow:
    def __init__(self, events, fail_face=None):
        self.events, self.fail_face = events, fail_face

    def packet(self, capture, native, face):
        if face == self.fail_face:
            raise RuntimeError('Injected shadow failure')
        if capture.rows or any(capture.returned):
            raise AssertionError('Decoded batch must be released before shadows')
        self.events.append(('shadow', native, face))
        return native, face


class PinnedLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        loop, cls.helpers = pinned_loop()
        cls.loop = staticmethod(loop)

    def fixture(self, phase=97, omit=None, batch_failure=None, shadow_failure=None):
        keys = ['part_' + str(index) for index in range(74)]
        groups = self.helpers.component_groups(keys)
        shadows = {'shadow_' + str(index): 'native_' + str(index) for index in range(6)}
        events = []
        writers = {key: SyntheticWriter(key, phase * 8, events) for key in keys + list(shadows)}
        return types.SimpleNamespace(groups=groups, shadows=shadows, events=events, writers=writers,
            capture=SyntheticCapture(groups, events, omit=omit, fail_face=batch_failure),
            shadow=SyntheticShadow(events, fail_face=shadow_failure))

    def test_actual_pinned_loop_all80_streams_resume_exact_slots_and_face_group_shadow_order(self):
        f = self.fixture()
        self.assertEqual([len(group) for group in f.groups], [14, 30, 30])
        for phase in [97, 98]:
            self.assertEqual(self.loop(f.capture, f.writers, f.shadow, f.groups, f.shadows,
                                       phase, phase + .5), phase + 1)
        expected = list(range(776, 792))
        self.assertEqual(len(f.writers), 80)
        for writer in f.writers.values():
            self.assertEqual([slot for slot, packet in writer.rows], expected)
            self.assertEqual(writer.count, 792)
            self.assertEqual(writer.flushes, 2)
        stages = [event for event in f.events if event[0] in ('snapshot', 'batch', 'shadow')]
        expected_stages = []
        for phase in [97, 98]:
            expected_stages.append(('snapshot', phase + .5))
            for face in range(8):
                expected_stages.extend(('batch', face, group) for group in range(3))
                expected_stages.extend(('shadow', native, face) for native in f.shadows.values())
        self.assertEqual(stages, expected_stages)
        self.assertEqual(f.capture.rows, [])
        self.assertTrue(all(not row for row in f.capture.returned))

    def test_missing_final_face_component_flushes_but_cannot_publish_checkpoint(self):
        f = self.fixture(omit=('part_0', 7))
        published = []
        with self.assertRaisesRegex(ValueError, 'All 80 streams'):
            published.append(self.loop(f.capture, f.writers, f.shadow, f.groups, f.shadows, 97, 97))
        self.assertEqual(published, [])
        self.assertTrue(all(writer.flushes == 1 for writer in f.writers.values()))
        self.assertEqual(f.writers['part_0'].count, 783)

    def test_batch_shadow_or_writer_failure_never_publishes_or_flushes_checkpoint(self):
        for operation in ['batch', 'shadow', 'writer']:
            with self.subTest(operation=operation):
                f = self.fixture(batch_failure=2 if operation == 'batch' else None,
                                 shadow_failure=2 if operation == 'shadow' else None)
                if operation == 'writer':
                    f.writers['part_0'].fail_add = True
                published = []
                with self.assertRaisesRegex(RuntimeError, 'Injected'):
                    published.append(self.loop(f.capture, f.writers, f.shadow, f.groups, f.shadows, 97, 97))
                self.assertEqual(published, [])
                self.assertTrue(all(writer.flushes == 0 for writer in f.writers.values()))

    def test_flush_failure_may_flush_prefix_but_never_publishes_checkpoint(self):
        f = self.fixture()
        f.writers['part_1'].fail_flush = True
        published = []
        with self.assertRaisesRegex(RuntimeError, 'Injected flush'):
            published.append(self.loop(f.capture, f.writers, f.shadow, f.groups, f.shadows, 97, 97))
        self.assertEqual(published, [])
        self.assertEqual(f.writers['part_0'].flushes, 1)
        self.assertEqual(f.writers['part_2'].flushes, 0)
        self.assertTrue(all(writer.count == 784 for writer in f.writers.values()))


class ExporterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        loop, cls.helpers = pinned_loop()
        cls.loop = staticmethod(loop)
        spec = importlib.util.spec_from_file_location('speed_bank_exporter_test_subject', HERE / 'speed_driver.py')
        cls.driver = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'continue_speed': subject}):
            spec.loader.exec_module(cls.driver)

    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix='exporter-', dir=WORK)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def fixture(self, omit=None, policy=None):
        retained = self.root / '_work'
        bank, runs = retained / 'synthetic-bank', retained / 'synthetic-runs'
        run = runs / 'test-run'
        attempt = run / 'attempt-1'
        bank.mkdir(parents=True)
        attempt.mkdir(parents=True)
        frozen = self.root / 'synthetic-frozen-inputs'
        frozen.mkdir()
        (frozen / 'fake.py').write_bytes(b'# Synthetic archive identity, never executed\n')
        item = dict(action='lance_walk', phases=99, frames=list(range(99)))
        save(frozen / 'inputs.json', dict(actions=[item]))
        base = save(retained / 'base.json', dict(schema='cat-low-memory-native-qualification/3'))
        policy = copy.deepcopy(policy or dict(affinity=20480, exrCodec='NONE', capturePolicy='bulk', threads=2, samples=64))
        speed_pin = save(retained / 'speed.json', dict(policy=policy))
        stop = bank / 'STOP'
        stop.write_bytes(b'Protected synthetic legacy stop\n')
        save(bank / 'LOW_MEMORY_WRITER_LOCK.json', dict(run=str(run), source_ref=SPEED_REF,
             qualification=base, speed_qualification=speed_pin, legacy_stop=subject.control.pin(stop)))
        action = bank / 'lance_walk'
        action.mkdir()
        progress = action / 'progress.json'
        save(progress, dict(producer_commit=subject.control.CORE, action='lance_walk', phases_done=97))
        events, writers = [], {}
        groups = self.helpers.component_groups(['part_' + str(index) for index in range(74)])
        capture = SyntheticCapture(groups, events, omit=omit)
        capture.cases = {key: {} for group in groups for key in group}
        capture.s = types.SimpleNamespace(cycles=types.SimpleNamespace(samples=64),
                                          render=types.SimpleNamespace(threads=2))
        capture.out = types.SimpleNamespace(format=types.SimpleNamespace(exr_codec='ZIP'))
        capture.fields = types.SimpleNamespace(format=types.SimpleNamespace(exr_codec='ZIP'))
        capture.diagnostics = lambda: dict(synthetic=True)
        capture.verify = lambda: {GUARD_KEY: True, 'maximum_snapshot_error_m': 0.0}
        shadow = SyntheticShadow(events)
        shadow.closed = False
        shadow.close = lambda: setattr(shadow, 'closed', True)

        class Writer(SyntheticWriter):
            """Metadata-only writer seam, never the native bank Writer."""
            def __init__(self, folder, key, count):
                super().__init__(key, count, events)
                self.path, self.index = folder / (key + '.fake-data'), folder / (key + '.fake-index')
                self.path.touch()
                self.index.touch()
                self.data = types.SimpleNamespace(closed=False)
                self.tail = dict(key=key, retained_slots=count, synthetic=True)
                writers[key] = self

            def close(self):
                self.data.closed = True

            def finish(self, expected):
                if self.count != expected:
                    raise ValueError('Incomplete synthetic writer finish')
                self.close()
                return dict(key=self.key, slots=self.count, synthetic=True)

        args = types.SimpleNamespace(bank=str(bank), run_root=str(run), attempt_root=str(attempt),
            action='lance_walk', source_ref=SPEED_REF, qualification=base['path'],
            qualification_sha256=base['sha256'], speed_qualification=speed_pin['path'],
            speed_qualification_sha256=speed_pin['sha256'])
        native = types.SimpleNamespace(Writer=Writer, emit_phase=self.loop, Shadow=lambda *args: shadow)
        return types.SimpleNamespace(bank=bank, runs=runs, run=run, attempt=attempt, frozen=frozen,
            progress=progress, before=subject.control.pin(progress), capture=capture, shadow=shadow,
            writers=writers, events=events, args=args, native=native, policy=policy)

    @contextmanager
    def boundaries(self, f):
        # These substitutes authorize only synthetic local paths and fake input
        # archives. Actual BankExporter and the pinned emit loop run unchanged.
        with patch.object(subject.control, 'WORK', self.root / '_work'), \
             patch.object(subject, 'RUNS', f.runs), patch.object(subject.reference, 'FROZEN', f.frozen), \
             patch.object(subject.reference, 'frozen_sources', return_value=None), \
             patch.object(subject, 'qualified_speed', return_value=dict(policy=f.policy, implementation=subject.implementation_for(f.policy))), \
             patch.object(subject, 'speed_source_pins', return_value={'synthetic/source.py': 'test-only'}), \
             patch.object(subject.control, 'source_pins', return_value={}):
            yield

    def exporter(self, f):
        return self.driver.BankExporter(f.args, native=f.native,
            capture_factory=lambda *args, **kwargs: f.capture,
            shadow_factory=lambda *args, **kwargs: f.shadow)

    def test_actual_bank_exporter_reuses_pinned_loop_and_publishes_only_complete_resumed_phases(self):
        f = self.fixture()
        self.assertIs(f.native.emit_phase, self.loop)
        with self.boundaries(f):
            self.exporter(f).run()
        progress = subject.control.read(f.progress)
        self.assertTrue(progress['complete'])
        self.assertEqual(progress['phases_done'], 99)
        self.assertEqual(len(f.writers), 80)
        for writer in f.writers.values():
            self.assertEqual([slot for slot, packet in writer.rows], list(range(776, 792)))
            self.assertTrue(writer.data.closed)
        self.assertTrue(f.shadow.closed)
        self.assertEqual(f.capture.out.format.exr_codec, 'NONE')
        self.assertEqual(f.capture.fields.format.exr_codec, 'NONE')
        self.assertTrue(subject.control.read(f.attempt / 'DRIVER_END.json')['success'])
        receipt = subject.control.read(f.progress.parent / 'receipt.json')
        self.assertFalse(receipt['partial'])
        self.assertEqual(receipt['slots'], 792)

    def test_actual_bank_exporter_checkpoint_failure_preserves_retained_progress_and_closes_owned_fakes(self):
        f = self.fixture(omit=('part_0', 7))
        with self.boundaries(f), self.assertRaisesRegex(ValueError, 'All 80 streams'):
            self.exporter(f).run()
        self.assertEqual(subject.control.pin(f.progress), f.before)
        self.assertFalse((f.attempt / 'POLICY_PROGRESS.json').exists())
        self.assertFalse((f.attempt / 'POLICY_CLOSED.json').exists())
        self.assertFalse((f.progress.parent / 'receipt.json').exists())
        end = subject.control.read(f.attempt / 'DRIVER_END.json')
        self.assertFalse(end['success'])
        self.assertEqual(end['phase_end'], 97)
        self.assertTrue(all(writer.flushes == 1 and writer.data.closed for writer in f.writers.values()))
        self.assertTrue(f.shadow.closed)

    def test_explicit_capture_and_shadow_factory_dispatch_for_each_reviewed_policy_pair(self):
        original_root = self.root
        try:
            for index, (capture, shadow) in enumerate([
                    ('bulk', 'original'), ('efficient', 'original'),
                    ('bulk', 'grouped-union'), ('efficient', 'grouped-union')]):
                with self.subTest(capture=capture, shadow=shadow):
                    self.root = original_root / str(index)
                    policy = dict(affinity=20480, exrCodec='NONE', capturePolicy=capture,
                                  shadowPolicy=shadow, threads=2, samples=64)
                    f = self.fixture(policy=policy)
                    selected = []

                    def frozen_shadow(*args):
                        selected.append('frozen-shadow')
                        return f.shadow

                    def module_spec(name, path):
                        selected.append(Path(path).name)
                        def load(module):
                            module.LowMemoryCapture = lambda *args, **kwargs: f.capture
                            module.Shadow = lambda *args, **kwargs: f.shadow
                        return types.SimpleNamespace(loader=types.SimpleNamespace(exec_module=load))

                    f.native.Shadow = frozen_shadow
                    exporter = self.driver.BankExporter(f.args, native=f.native)
                    with self.boundaries(f), \
                         patch.object(self.driver.importlib.util, 'spec_from_file_location', side_effect=module_spec), \
                         patch.object(self.driver.importlib.util, 'module_from_spec', side_effect=lambda spec: types.SimpleNamespace()):
                        exporter.run()
                    self.assertEqual(selected, [
                        'efficient_capture.py' if capture == 'efficient' else 'speed_capture.py',
                        'shadow_union.py' if shadow == 'grouped-union' else 'frozen-shadow'])
                    receipt = subject.control.read(f.progress.parent / 'receipt.json')
                    self.assertEqual(subject.control.read(f.attempt / 'POLICY.json')['implementation'],
                                     subject.implementation_for(policy))
                    self.assertIn('qualified grouped-union' if shadow == 'grouped-union' else 'Unchanged frozen',
                                  receipt['shadow_source'])
        finally:
            self.root = original_root


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='receipt-', dir=WORK)
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        self.retained = self.root / '_work'
        self.retained.mkdir()

    @contextmanager
    def fixture_scope(self, name):
        before_root, before_retained = self.root, self.retained
        self.root = before_root / name
        self.retained = self.root / '_work'
        self.retained.mkdir(parents=True)
        try:
            yield
        finally:
            self.root, self.retained = before_root, before_retained

    def fixture(self, selected_policy=None):
        selected_policy = copy.deepcopy(selected_policy or dict(affinity=20480, exrCodec='ZIP', capturePolicy='bulk', threads=2, samples=64))
        namespace = self.root / 'runtime/cataphract-export-speed-20261029'
        namespace.mkdir(parents=True)
        base_namespace = self.root / 'runtime/cataphract-low-memory-pilot-20261029'
        base_namespace.mkdir(parents=True)
        sources = {}
        all_speed_names = tuple(dict.fromkeys((*subject.SPEED_SOURCE_NAMES, 'qualify_speed.py', 'profile_phase.py',
            'efficient_capture.py', 'redundant_writes.py', 'shadow_union.py', 'shadow_union_worker.py')))
        for name in all_speed_names:
            target = namespace / name
            target.write_bytes((name + '\n').encode())
            sources[target.relative_to(self.root).as_posix()] = subject.control.sha(target)
        for name in ['cache_capture.py', 'policy.py', 'reference.py', 'supervise.py']:
            (base_namespace / name).write_bytes((name + '\n').encode())
        selected_names = subject.selected_capture_names(selected_policy)
        continuation = {name: digest for name, digest in sources.items()
                        if Path(name).name in (*subject.SPEED_SOURCE_NAMES, *selected_names)}
        base_path = self.retained / 'base-qualification.json'
        base = save(base_path, dict(schema='cat-low-memory-native-qualification/3', passed=True))
        catalog = dict(action='lance_walk', phases=128, frames=list(range(128)))
        guard = {GUARD_KEY: True, 'source': catalog, 'maximum_snapshot_error_m': 0.0}
        manifests, bodies, jobs, job_bodies = [], [], [], []
        for index, policy in enumerate(['original', selected_policy['capturePolicy']]):
            evidence = self.retained / policy
            evidence.mkdir()
            manifest_path = evidence / 'manifest.json'
            executed = [dict(subject.control.pin(namespace / 'profile_phase.py'), source_ref=SPEED_REF)]
            executed += [dict(subject.control.pin(base_namespace / name), source_ref=BASE_REF)
                         for name in ['cache_capture.py', 'policy.py', 'reference.py']]
            if index:
                executed += [dict(subject.control.pin(namespace / name), source_ref=SPEED_REF) for name in selected_names]
            output = self.retained / (policy + '-synthetic-packet-root')
            body = dict(schema='cat-low-memory-packets/1', core=subject.control.CORE,
                source_ref=SPEED_REF, scenarios=copy.deepcopy(subject.SCENARIOS), capture_policy=policy,
                directory=str(output), packets=[dict(action='lance_walk', phase=phase, face=face, part='part_' + str(part),
                    file=f'p{phase}_f{face}_part{part}.synthetic', bytes=12, sha256='a' * 64)
                    for phase in [96, 97] for face in range(8) for part in range(80)],
                source_guard_before=copy.deepcopy(guard), source_guard=copy.deepcopy(guard), executed=executed,
                quality=dict(samples=64, device='GPU', threads=2, exr_codec='ZIP' if index == 0 else selected_policy['exrCodec'],
                             adaptive_sampling=False, seed=0, denoise=False),
                phase_seconds=[dict(phase=96, seconds=100. if index == 0 else 80.),
                               dict(phase=97, seconds=100. if index == 0 else 80.)])
            if index and 'shadowPolicy' in selected_policy:
                body['shadow_policy'] = selected_policy['shadowPolicy']
            manifests.append(save(manifest_path, body))
            bodies.append(body)
            job = dict(schema='cat-native-speed-supervision/1', state='CLOSED', exit_code=0,
                reason=None, error=None, executedUnchanged=True, closedProfileManifest=True,
                affinity=49152 if index == 0 else 20480, initialMemory=dict(scopeProcessCount=150),
                minimum_availablePhysical=5 * subject.GIB,
                minimum_processAvailableCommit=5 * subject.GIB,
                minimum_systemAvailableCommit=5 * subject.GIB,
                floorsBytes=dict(physical=4 * subject.GIB, processCommit=4 * subject.GIB, systemCommit=4 * subject.GIB),
                admissionBytes=dict(physical=10 * subject.GIB, processCommit=13 * subject.GIB, systemCommit=13 * subject.GIB),
                evidence=str(evidence), output=str(output), executed=[
                    dict(subject.control.pin(namespace / 'profile_run.py'), source_ref=SPEED_REF),
                    dict(subject.control.pin(namespace / 'profile_phase.py'), source_ref=SPEED_REF),
                    dict(subject.control.pin(namespace / 'system_probe.py'), source_ref=subject.profile_run.PROBE_REF),
                    dict(subject.control.pin(base_namespace / 'supervise.py'), source_ref=BASE_REF)])
            job['argv'] = self.job_argv(job, body, policy, codec=body['quality']['exr_codec'],
                                      shadow=body.get('shadow_policy'))
            jobs.append(save(evidence / 'supervision.json', job))
            job_bodies.append(job)
        binary_path = self.retained / 'synthetic-strict-comparator.dll'
        binary_path.write_bytes(b'fake comparator authority identity, never executed\n')
        # Explicit portable trust-pin substitution, not a production binary.
        patcher = patch.object(subject.control, 'STRICT_COMPARATOR_SHA256', subject.control.sha(binary_path))
        patcher.start()
        self.addCleanup(patcher.stop)
        report_path = self.retained / 'strict-report.json'
        report = dict(schema='cat-low-memory-comparison/1', passed=True, synthetic=False,
            actualProductionDecoderCompositorAndShadow=True,
            productionSourceCommit=subject.control.PRODUCTION_SOURCE,
            productionSourceHashes=subject.control.PRODUCTION_HASHES,
            scenarios=copy.deepcopy(subject.SCENARIOS), packetPairs=1280, compositions=26496,
            rawOriginExtentChanges=0, rawAlphaChanges=0, extentChanges=0, changedColourAlphaBytes=0,
            changedMaskBytes=0, changedShadowBytes=0, maximumMaskByteDifference=0, maximumColourByteDifference=1,
            manifests={role: {key: row[key] for key in ['path', 'sha256']}
                       for role, row in zip(['left', 'right'], manifests)})
        comparison = dict(save(report_path, report), passed=True, binary=subject.control.pin(binary_path))
        invocation = dict(exit_code=0, failure=None, binary=subject.control.pin(binary_path),
            argv=['dotnet', str(binary_path), '--left', manifests[0]['path'], '--right', manifests[1]['path'],
                  '--out', str(report_path)])
        invocation_pin = save(self.retained / 'strict-job.json', invocation)
        archives, archive_proofs = [], []
        for index, manifest in enumerate(bodies):
            archive = self.retained / f'fake-archive-{index}.zip'
            # Consumer verifies retained binary identity and the separately
            # emitted verification JSON; actual ZIP content is a qualifier
            # authority boundary, deliberately not claimed by this fixture.
            archive.write_bytes(b'Synthetic archive identity only; not ZIP contents\n')
            row = dict(archive=subject.control.pin(archive), manifest=copy.deepcopy(manifests[index]))
            proof = dict(schema='cat-native-proof-archive/1', passed=True,
                archive=copy.deepcopy(row['archive']), manifest=copy.deepcopy(row['manifest']),
                memberCount=1280, totalBytes=sum(packet['bytes'] for packet in manifest['packets']),
                entries=[{key: packet[key] for key in ['file', 'bytes', 'sha256']} for packet in manifest['packets']],
                verifiedUtc='synthetic-fixture-only')
            row['verification'] = save(self.retained / f'archive-verification-{index}.json', proof)
            archives.append(row)
            archive_proofs.append(proof)
        value = dict(schema='cat-native-speed-qualification/1', passed=True, core=subject.control.CORE,
            implementation=subject.implementation_for(selected_policy), baseQualification=base, sourceRef=SPEED_REF,
            continuationSources=continuation,
            captureSources={'runtime/cataphract-export-speed-20261029/'+name:
                            sources['runtime/cataphract-export-speed-20261029/'+name] for name in selected_names},
            policy=selected_policy,
            manifests=manifests, comparison=comparison, comparisonInvocation=invocation_pin,
            timing=dict(passed=True, minimumImprovementFraction=.15,
                        baselinePhaseSeconds=copy.deepcopy(bodies[0]['phase_seconds']),
                        candidatePhaseSeconds=copy.deepcopy(bodies[1]['phase_seconds'])),
            memory=dict(passed=True, evidence=jobs), proofArchives=archives, qualificationSourceRef=QUALIFIER_REF,
            qualificationSources=[subject.control.pin(namespace / 'qualify_speed.py')])
        return types.SimpleNamespace(value=value, base=base, report=report, invocation=invocation,
            manifests=bodies, jobs=job_bodies, catalog=catalog, sources=continuation, archive_proofs=archive_proofs,
            historical_sources={})

    @staticmethod
    def job_argv(job, manifest, policy, codec='ZIP', shadow=None):
        command = [str(subject.profile_run.BLENDER), '--background', '--factory-startup', '-t', '2',
                '--python-exit-code', '1', '--python', str(subject.HERE / 'profile_phase.py'), '--',
                '--action', 'lance_walk', '--phases', '96,97', '--out', job['output'],
                '--evidence', job['evidence'], '--source-ref', manifest['source_ref'],
                '--exr-codec', codec, '--capture-policy', policy]
        return command + ['--shadow-policy', shadow] if shadow is not None else command

    @contextmanager
    def authorities(self, fixture):
        """Only base-Q3/Git authority is substituted; file pin checks stay real."""
        def committed(row, root):
            target = Path(row['path']).resolve()
            self.assertTrue(target.is_relative_to(root))
            self.assertIn(row['source_ref'], [SPEED_REF, QUALIFIER_REF, BASE_REF, HISTORICAL_REF, subject.profile_run.PROBE_REF])
            canonical = fixture.historical_sources.get((row['source_ref'], str(target)),
                                                       target.read_bytes().replace(b'\r\n', b'\n'))
            self.assertTrue(any(len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256']
                                for data in [canonical, canonical.replace(b'\n', b'\r\n')]))
            return hashlib.sha256(canonical).hexdigest()
        with patch.object(subject.control, 'qualified', return_value=dict(schema='cat-low-memory-native-qualification/3', passed=True)), \
             patch.object(subject, 'speed_source_pins', return_value=fixture.sources), \
             patch.object(subject.control, 'source_pins', return_value={}), \
             patch.object(subject, '_committed_row', side_effect=committed), \
             patch.object(subject.reference, 'read', return_value=dict(actions=[fixture.catalog])):
            yield

    def test_complete_speed_receipt_passes_actual_gates_with_explicit_authority_substitutions(self):
        f = self.fixture()
        with self.authorities(f):
            self.assertIs(subject.validate_speed_receipt(f.value, f.base, SPEED_REF, root=self.root), f.value)

    def persist(self, fixture, *, manifests=None, jobs=None, report=None, invocation=None):
        """Reset all small proof files before each independent negative control."""
        value = copy.deepcopy(fixture.value)
        bodies = fixture.manifests if manifests is None else manifests
        for row, body in zip(value['manifests'], bodies):
            row.update(save(row['path'], body))
        strict = copy.deepcopy(fixture.report if report is None else report)
        if report is None:
            strict['manifests'] = {role: {key: row[key] for key in ['path', 'sha256']}
                                  for role, row in zip(['left', 'right'], value['manifests'])}
        value['comparison'].update(save(value['comparison']['path'], strict))
        value['comparisonInvocation'].update(save(value['comparisonInvocation']['path'],
                                                   fixture.invocation if invocation is None else invocation))
        for row, body in zip(value['memory']['evidence'], fixture.jobs if jobs is None else jobs):
            row.update(save(row['path'], body))
        for index, row in enumerate(value['proofArchives']):
            row['manifest'] = copy.deepcopy(value['manifests'][index])
            proof = copy.deepcopy(fixture.archive_proofs[index])
            proof['manifest'] = copy.deepcopy(row['manifest'])
            proof['entries'] = [{key: packet[key] for key in ['file', 'bytes', 'sha256']}
                                for packet in bodies[index]['packets']]
            proof['totalBytes'] = sum(packet['bytes'] for packet in bodies[index]['packets'])
            row['verification'].update(save(row['verification']['path'], proof))
        value['timing'].update(baselinePhaseSeconds=copy.deepcopy(bodies[0]['phase_seconds']),
                               candidatePhaseSeconds=copy.deepcopy(bodies[1]['phase_seconds']))
        return value

    def test_lossless_none_transport_can_pass_without_changing_other_quality_fields(self):
        f = self.fixture()
        manifests = copy.deepcopy(f.manifests)
        manifests[1]['quality']['exr_codec'] = 'NONE'
        jobs = copy.deepcopy(f.jobs)
        jobs[1]['argv'] = self.job_argv(jobs[1], manifests[1], 'bulk', codec='NONE')
        value = self.persist(f, manifests=manifests, jobs=jobs)
        value['policy']['exrCodec'] = 'NONE'
        with self.authorities(f):
            self.assertIs(subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root), value)

    def test_receipt_schema_identity_base_source_and_selected_policy_are_mandatory(self):
        f = self.fixture()
        cases = [('schema', 'cat-low-memory-native-qualification/3'), ('passed', False),
                 ('core', '0' * 40), ('implementation', 'unqualified-speed-policy'),
                 ('sourceRef', '3' * 40), ('baseQualification', {**f.base, 'sha256': '0' * 64}),
                 ('continuationSources', {}), ('captureSources', {})]
        for field, bad in cases:
            with self.subTest(field=field):
                value = self.persist(f)
                value[field] = bad
                with self.authorities(f), self.assertRaises(ValueError):
                    subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)
        for field, bad in [('affinity', 49152), ('exrCodec', 'LOSSY'), ('capturePolicy', 'original'),
                           ('threads', 1), ('samples', 32)]:
            with self.subTest(policy=field):
                value = self.persist(f)
                value['policy'][field] = bad
                with self.authorities(f), self.assertRaises(ValueError):
                    subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)

    def test_base_q3_pin_is_checked_after_the_explicit_base_authority_boundary(self):
        f = self.fixture()
        with self.authorities(f), \
             patch.object(subject.control, 'qualified', return_value=dict(schema='cat-low-memory-native-qualification/2')), \
             self.assertRaisesRegex(ValueError, 'baseQ3'):
            subject.validate_speed_receipt(f.value, f.base, SPEED_REF, root=self.root)
        Path(f.base['path']).write_bytes(Path(f.base['path']).read_bytes() + b'\n')
        with self.authorities(f), self.assertRaisesRegex(ValueError, 'baseQ3'):
            subject.validate_speed_receipt(f.value, f.base, SPEED_REF, root=self.root)

    def test_retained_evidence_path_bytes_and_hash_are_verified(self):
        f = self.fixture()
        for change in [dict(bytes=f.value['comparison']['bytes'] + 1), dict(sha256='0' * 64)]:
            with self.subTest(change=change):
                row = {**f.value['comparison'], **change}
                with self.assertRaisesRegex(ValueError, 'pin changed'):
                    subject._retained(row, self.root)
        outside = self.root / 'outside-retained-work.json'
        row = save(outside, {})
        with self.assertRaisesRegex(ValueError, 'outside disposable'):
            subject._retained(row, self.root)
        target = Path(f.value['comparison']['path'])
        target.write_bytes(target.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'pin changed'):
            subject._retained(f.value['comparison'], self.root)

    def test_strict_report_typed_full_coverage_exact_outputs_rgb_and_source_are_required(self):
        f = self.fixture()
        cases = [('passed', False), ('synthetic', True), ('actualProductionDecoderCompositorAndShadow', False),
                 ('schema', 'cat-native-variation-comparison/2'),
                 ('productionSourceCommit', '0' * 40), ('productionSourceHashes', {}), ('scenarios', []),
                 ('packetPairs', 1279), ('packetPairs', 1280.0),
                 ('compositions', 26495), ('compositions', 26496.0),
                 ('maximumColourByteDifference', 2), ('maximumColourByteDifference', -1),
                 ('maximumColourByteDifference', True), ('maximumColourByteDifference', 1.0)]
        for field in ['rawOriginExtentChanges', 'rawAlphaChanges', 'extentChanges', 'changedColourAlphaBytes',
                      'changedMaskBytes', 'changedShadowBytes', 'maximumMaskByteDifference']:
            cases.extend([(field, 1), (field, False), (field, 0.0)])
        for field, bad in cases:
            with self.subTest(field=field, bad=bad):
                report = {**f.report, field: bad}
                value = self.persist(f, report=report)
                with self.assertRaises(ValueError):
                    subject._strict_gate(value, self.root)

    def test_strict_report_manifest_roles_binary_and_actual_invocation_are_bound(self):
        f = self.fixture()
        for role in ['left', 'right']:
            with self.subTest(role=role):
                report = copy.deepcopy(f.report)
                report['manifests'][role]['sha256'] = '0' * 64
                value = self.persist(f, report=report)
                with self.assertRaisesRegex(ValueError, 'manifest role'):
                    subject._strict_gate(value, self.root)
        invocations = [{**f.invocation, 'exit_code': 1}, {**f.invocation, 'exit_code': False},
                       {**f.invocation, 'failure': 'injected-failure'},
                       {**f.invocation, 'argv': f.invocation['argv'][:-1]},
                       {**f.invocation, 'argv': f.invocation['argv'] + ['--extra']},
                       {**f.invocation, 'binary': {**f.invocation['binary'], 'sha256': '0' * 64}}]
        swapped = copy.deepcopy(f.invocation)
        swapped['argv'][3], swapped['argv'][5] = swapped['argv'][5], swapped['argv'][3]
        invocations.append(swapped)
        for index, invocation in enumerate(invocations):
            with self.subTest(invocation=index):
                value = self.persist(f, invocation=invocation)
                with self.assertRaises(AssertionError):
                    subject._strict_gate(value, self.root)
        value = self.persist(f)
        binary = Path(value['comparison']['binary']['path'])
        binary.write_bytes(binary.read_bytes() + b'replacement\n')
        replacement = subject.control.pin(binary)
        invocation = {**f.invocation, 'binary': replacement}
        value = self.persist(f, invocation=invocation)
        value['comparison']['binary'] = replacement
        with self.assertRaises(AssertionError):
            subject._strict_gate(value, self.root)

    def test_timing_requires_15percent_aggregate_and_each_phase_strictly_faster(self):
        f = self.fixture()
        for seconds in [[85., 85.], [90., 70.]]:
            with self.subTest(accepted=seconds):
                manifests = copy.deepcopy(f.manifests)
                for row, value in zip(manifests[1]['phase_seconds'], seconds):
                    row['seconds'] = value
                value = self.persist(f, manifests=manifests)
                subject._timing_gate(value, manifests)
        for seconds in [[86., 85.], [100., 60.], [101., 50.]]:
            with self.subTest(refused=seconds):
                manifests = copy.deepcopy(f.manifests)
                for row, value in zip(manifests[1]['phase_seconds'], seconds):
                    row['seconds'] = value
                value = self.persist(f, manifests=manifests)
                with self.assertRaisesRegex(ValueError, 'did not improve'):
                    subject._timing_gate(value, manifests)

    def test_timing_is_bound_to_finite_complete_native_phase_rows_and_predeclared_floor(self):
        f = self.fixture()
        for floor in [.149, 1., float('nan'), float('inf'), True]:
            with self.subTest(floor=floor):
                value = copy.deepcopy(f.value)
                value['timing']['minimumImprovementFraction'] = floor
                with self.assertRaises(ValueError):
                    subject._timing_gate(value, f.manifests)
        for arm in [0, 1]:
            for seconds in [0., -1., float('nan'), float('inf'), True]:
                with self.subTest(arm=arm, seconds=seconds):
                    manifests = copy.deepcopy(f.manifests)
                    manifests[arm]['phase_seconds'][0]['seconds'] = seconds
                    value = self.persist(f, manifests=manifests)
                    with self.assertRaises(ValueError):
                        subject._timing_gate(value, manifests)
        value = copy.deepcopy(f.value)
        value['timing']['candidatePhaseSeconds'][0]['seconds'] = 1.
        with self.assertRaisesRegex(ValueError, 'bind actual native phases'):
            subject._timing_gate(value, f.manifests)
        for arm in [0, 1]:
            manifests = copy.deepcopy(f.manifests)
            manifests[arm]['phase_seconds'].reverse()
            value = self.persist(f, manifests=manifests)
            with self.assertRaisesRegex(ValueError, 'complete phase timings'):
                subject._timing_gate(value, manifests)

    def test_manifest_complete_two_phase_eight_face_unique_domain_is_required(self):
        f = self.fixture()
        cases = []
        for change in [dict(schema='wrong'), dict(core='0' * 40), dict(scenarios=[]), dict(capture_policy='bulk')]:
            cases.append({**f.manifests[0], **change})
        cases.append({**f.manifests[0], 'packets': f.manifests[0]['packets'][:-1]})
        duplicate = copy.deepcopy(f.manifests[0])
        duplicate['packets'][-1] = copy.deepcopy(duplicate['packets'][0])
        cases.append(duplicate)
        missing_face = copy.deepcopy(f.manifests[0])
        missing_face['packets'][-1]['face'] = 8
        cases.append(missing_face)
        for index, manifest in enumerate(cases):
            with self.subTest(index=index), self.authorities(f), self.assertRaises(ValueError):
                subject._manifest_gate(manifest, 'original', self.root)

    def test_manifest_exact_source_pose_guards_and_quality_are_required(self):
        f = self.fixture()
        for stage in ['source_guard_before', 'source_guard']:
            for field, bad in [(GUARD_KEY, False), ('source', {}), ('maximum_snapshot_error_m', 4e-6),
                               ('maximum_snapshot_error_m', -1.), ('maximum_snapshot_error_m', float('nan'))]:
                with self.subTest(stage=stage, field=field, bad=bad):
                    manifest = copy.deepcopy(f.manifests[0])
                    manifest[stage][field] = bad
                    with self.authorities(f), self.assertRaisesRegex(ValueError, 'source/pose guard'):
                        subject._manifest_gate(manifest, 'original', self.root)
        for field, bad in [('samples', 32), ('samples', 64.0), ('device', 'CPU'), ('threads', 4), ('threads', 2.0)]:
            with self.subTest(quality=field):
                manifest = copy.deepcopy(f.manifests[0])
                manifest['quality'][field] = bad
                with self.authorities(f), self.assertRaisesRegex(ValueError, 'quality/thread'):
                    subject._manifest_gate(manifest, 'original', self.root)

    def test_candidate_capture_execution_same_corpus_and_unselected_quality_changes_refuse(self):
        f = self.fixture()
        for operation in ['capture-not-executed', 'same-corpus', 'changed-seed', 'wrong-codec']:
            with self.subTest(operation=operation):
                manifests = copy.deepcopy(f.manifests)
                if operation == 'capture-not-executed':
                    manifests[1]['executed'] = manifests[1]['executed'][:1]
                elif operation == 'same-corpus':
                    manifests[1]['directory'] = manifests[0]['directory']
                elif operation == 'changed-seed':
                    manifests[1]['quality']['seed'] = 1
                else:
                    manifests[1]['quality']['exr_codec'] = 'NONE'
                value = self.persist(f, manifests=manifests)
                with self.authorities(f), self.assertRaises(ValueError):
                    subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)

    def test_both_native_supervisions_require_closed_success_unchanged_inputs_and_exact_invocation(self):
        f = self.fixture()
        for arm in [0, 1]:
            cases = [('schema', 'wrong'), ('state', 'STOPPED_OR_FAILED'), ('exit_code', 1), ('exit_code', False),
                     ('reason', 'memory-reserve'), ('error', 'injected'), ('executedUnchanged', False),
                     ('closedProfileManifest', False), ('affinity', 1),
                     ('initialMemory', dict(scopeProcessCount=4)), ('argv', f.jobs[arm]['argv'][:-1]),
                     ('output', str(self.retained / 'unmeasured-output')),
                     ('evidence', str(self.retained / 'unmeasured-evidence'))]
            for field, bad in cases:
                with self.subTest(arm=arm, field=field):
                    jobs = copy.deepcopy(f.jobs)
                    jobs[arm][field] = bad
                    value = self.persist(f, jobs=jobs)
                    with self.authorities(f), self.assertRaises(ValueError):
                        subject._supervision_gate(value, f.manifests, self.root)

    def test_all_three_memory_floors_and_exact_admission_policies_are_enforced_for_each_job(self):
        f = self.fixture()
        for arm in [0, 1]:
            for field in ['availablePhysical', 'processAvailableCommit', 'systemAvailableCommit']:
                for amount in [4 * subject.GIB - 1, float(4 * subject.GIB), True]:
                    with self.subTest(arm=arm, floor=field, amount=amount):
                        jobs = copy.deepcopy(f.jobs)
                        jobs[arm]['minimum_' + field] = amount
                        value = self.persist(f, jobs=jobs)
                        with self.authorities(f), self.assertRaisesRegex(ValueError, 'reserve exceeded'):
                            subject._supervision_gate(value, f.manifests, self.root)
            for field in ['floorsBytes', 'admissionBytes']:
                jobs = copy.deepcopy(f.jobs)
                jobs[arm][field]['systemCommit'] -= 1
                value = self.persist(f, jobs=jobs)
                with self.authorities(f), self.assertRaisesRegex(ValueError, 'resource policy'):
                    subject._supervision_gate(value, f.manifests, self.root)

    def test_qualifier_and_capture_source_files_are_bound_to_executed_proof(self):
        f = self.fixture()
        value = self.persist(f)
        value['qualificationSources'] = []
        with self.authorities(f), self.assertRaisesRegex(ValueError, 'Committed speed qualifier'):
            subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)
        value = self.persist(f)
        capture = self.root / 'runtime/cataphract-export-speed-20261029/speed_capture.py'
        capture.write_bytes(capture.read_bytes() + b'changed\n')
        # Exercise the production content-hash binding while substituting only
        # the already-declared Git authority for stale executed-source pins.
        with self.authorities(f), patch.object(subject, '_committed_row', return_value=None), \
             self.assertRaisesRegex(ValueError, 'capture was not executed'):
            subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)

    def test_both_native_proof_archives_and_ordered_manifest_roles_are_required(self):
        f = self.fixture()
        subject._archive_gate(f.value, f.manifests, self.root)
        for rows in [[], f.value['proofArchives'][:1], list(reversed(f.value['proofArchives'])),
                     [f.value['proofArchives'][0]] * 2]:
            with self.subTest(rows=len(rows)):
                value = {**f.value, 'proofArchives': rows}
                with self.assertRaises(ValueError):
                    subject._archive_gate(value, f.manifests, self.root)
        value = copy.deepcopy(f.value)
        value['proofArchives'][0]['archive']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'pin changed'):
            subject._archive_gate(value, f.manifests, self.root)

    def test_archive_verification_requires_exact_complete_entries_counts_status_and_identity(self):
        f = self.fixture()
        for arm in [0, 1]:
            cases = [('schema', 'wrong'), ('passed', False), ('memberCount', 1279), ('memberCount', 1280.0),
                     ('totalBytes', 15359), ('totalBytes', 15360.0), ('verifiedUtc', ''),
                     ('entries', f.archive_proofs[arm]['entries'][:-1]),
                     ('archive', f.value['proofArchives'][1 - arm]['archive']),
                     ('manifest', f.value['manifests'][1 - arm])]
            changed_entries = copy.deepcopy(f.archive_proofs[arm]['entries'])
            changed_entries[0]['sha256'] = '0' * 64
            cases.append(('entries', changed_entries))
            for field, bad in cases:
                with self.subTest(arm=arm, field=field):
                    value = self.persist(f)
                    proof = {**f.archive_proofs[arm], field: bad}
                    row = value['proofArchives'][arm]['verification']
                    row.update(save(row['path'], proof))
                    with self.assertRaisesRegex(ValueError, 'verification differs'):
                        subject._archive_gate(value, f.manifests, self.root)

    def test_all_explicit_capture_shadow_pairs_bind_the_complete_closure_and_keep_primary_strict_gates(self):
        for index, (capture, shadow) in enumerate([
                ('bulk', 'original'), ('efficient', 'original'),
                ('bulk', 'grouped-union'), ('efficient', 'grouped-union')]):
            with self.subTest(capture=capture, shadow=shadow), self.fixture_scope(str(index)):
                policy = dict(affinity=20480, exrCodec='NONE', capturePolicy=capture,
                              shadowPolicy=shadow, threads=2, samples=64)
                f = self.fixture(selected_policy=policy)
                expected = {'runtime/cataphract-export-speed-20261029/' + name
                            for name in subject.selected_capture_names(policy)}
                self.assertEqual(set(f.value['captureSources']), expected)
                with self.authorities(f):
                    self.assertIs(subject.validate_speed_receipt(f.value, f.base, SPEED_REF, root=self.root), f.value)
                value = self.persist(f, report={**f.report, 'changedMaskBytes': 1})
                with self.authorities(f), self.assertRaisesRegex(ValueError, 'Strict speed identity failed'):
                    subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)

    def test_native_manifest_and_supervisor_source_domains_and_refs_are_exact(self):
        policy = dict(affinity=20480, exrCodec='ZIP', capturePolicy='efficient',
                      shadowPolicy='grouped-union', threads=2, samples=64)
        f = self.fixture(selected_policy=policy)
        for arm in [0, 1]:
            for operation in ['missing', 'duplicate', 'wrong-base-ref', 'wrong-native-ref']:
                with self.subTest(manifest=arm, operation=operation):
                    manifest = copy.deepcopy(f.manifests[arm])
                    if operation == 'missing':
                        manifest['executed'].pop()
                    elif operation == 'duplicate':
                        manifest['executed'][-1] = copy.deepcopy(manifest['executed'][0])
                    elif operation == 'wrong-base-ref':
                        next(row for row in manifest['executed'] if Path(row['path']).name == 'cache_capture.py')['source_ref'] = SPEED_REF
                    else:
                        manifest['executed'][0]['source_ref'] = HISTORICAL_REF
                    with self.authorities(f), self.assertRaisesRegex(ValueError, 'source (domain|ref) differs'):
                        subject._manifest_gate(manifest, 'original' if arm == 0 else 'efficient', self.root)
            for operation in ['missing', 'duplicate', 'wrong-supervise-ref', 'wrong-probe-ref', 'wrong-profile-ref']:
                with self.subTest(supervisor=arm, operation=operation):
                    jobs = copy.deepcopy(f.jobs)
                    rows = jobs[arm]['executed']
                    if operation == 'missing':
                        rows.pop()
                    elif operation == 'duplicate':
                        rows[-1] = copy.deepcopy(rows[0])
                    else:
                        name = {'wrong-supervise-ref': 'supervise.py', 'wrong-probe-ref': 'system_probe.py',
                                'wrong-profile-ref': 'profile_phase.py'}[operation]
                        next(row for row in rows if Path(row['path']).name == name)['source_ref'] = HISTORICAL_REF
                    value = self.persist(f, jobs=jobs)
                    with self.authorities(f), self.assertRaisesRegex(ValueError, 'source (domain|ref) differs'):
                        subject._supervision_gate(value, f.manifests, self.root)
        for name in subject.selected_capture_names(policy):
            with self.subTest(missing_capture_source=name):
                value = self.persist(f)
                del value['captureSources']['runtime/cataphract-export-speed-20261029/' + name]
                with self.authorities(f), self.assertRaisesRegex(ValueError, 'capture closure changed'):
                    subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)
        manifests = copy.deepcopy(f.manifests)
        manifests[1]['shadow_policy'] = 'original'
        value = self.persist(f, manifests=manifests)
        with self.authorities(f), self.assertRaisesRegex(ValueError, 'shadow selection differs'):
            subject._supervision_gate(value, manifests, self.root)

    def test_historical_profiler_is_allowed_but_valid_old_adapter_cannot_qualify_current_closure(self):
        policy = dict(affinity=20480, exrCodec='ZIP', capturePolicy='efficient',
                      shadowPolicy='grouped-union', threads=2, samples=64)
        f = self.fixture(selected_policy=policy)
        jobs = copy.deepcopy(f.jobs)
        row = next(row for row in jobs[0]['executed'] if Path(row['path']).name == 'profile_run.py')
        old = b'# independently committed historical profiler harness\n'
        row.update(source_ref=HISTORICAL_REF, bytes=len(old), sha256=hashlib.sha256(old).hexdigest())
        f.historical_sources[(HISTORICAL_REF, str(Path(row['path']).resolve()))] = old
        value = self.persist(f, jobs=jobs)
        with self.authorities(f):
            self.assertIs(subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root), value)
        for name in subject.selected_capture_names(policy):
            with self.subTest(historical_adapter=name):
                f.historical_sources.clear()
                manifests = copy.deepcopy(f.manifests)
                candidate = manifests[1]
                candidate['source_ref'] = HISTORICAL_REF
                for row in candidate['executed']:
                    if Path(row['path']).parent.name == 'cataphract-export-speed-20261029':
                        row['source_ref'] = HISTORICAL_REF
                        if Path(row['path']).name == name:
                            old = ('# historical adapter differs: ' + name + '\n').encode()
                            f.historical_sources[(HISTORICAL_REF, str(Path(row['path']).resolve()))] = old
                            row.update(bytes=len(old), sha256=hashlib.sha256(old).hexdigest())
                jobs = copy.deepcopy(f.jobs)
                jobs[1]['argv'] = self.job_argv(jobs[1], candidate, 'efficient', shadow='grouped-union')
                next(row for row in jobs[1]['executed'] if Path(row['path']).name == 'profile_phase.py')['source_ref'] = HISTORICAL_REF
                value = self.persist(f, manifests=manifests, jobs=jobs)
                with self.authorities(f):
                    # The old declared blob itself is valid, so the exact source
                    # domain gate must pass before current-adapter binding fails.
                    subject._manifest_gate(candidate, 'efficient', self.root)
                    with self.assertRaisesRegex(ValueError, 'Candidate capture was not executed by native proof'):
                        subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)


class SourceAndRetryTests(unittest.TestCase):
    def test_explicit_policy_closures_implementations_and_current_source_pins_include_every_adapter(self):
        prefix = ['speed_capture.py']
        for capture, shadow, expected in [
                ('bulk', 'original', prefix),
                ('efficient', 'original', prefix + ['efficient_capture.py', 'redundant_writes.py']),
                ('bulk', 'grouped-union', prefix + ['shadow_union.py', 'shadow_union_worker.py']),
                ('efficient', 'grouped-union', prefix + ['efficient_capture.py', 'redundant_writes.py',
                                                        'shadow_union.py', 'shadow_union_worker.py'])]:
            with self.subTest(capture=capture, shadow=shadow):
                policy = dict(capturePolicy=capture, shadowPolicy=shadow)
                self.assertEqual(subject.selected_capture_names(policy), tuple(expected))
                implementation = (subject.IMPLEMENTATION if (capture, shadow) == ('bulk', 'original') else
                                  'frozen-all-tiles-' + capture + '-' + shadow + '-v1')
                self.assertEqual(subject.implementation_for(policy), implementation)
        self.assertEqual(subject.selected_capture_names(dict(capturePolicy='bulk')), ('speed_capture.py',))
        for policy in [dict(capturePolicy='unknown'), dict(capturePolicy='bulk', shadowPolicy='unknown')]:
            with self.assertRaises(ValueError):
                subject.selected_capture_names(policy)
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='closure-sources-', dir=WORK) as folder:
            root = Path(folder)
            namespace = root / 'runtime/cataphract-export-speed-20261029'
            namespace.mkdir(parents=True)
            policy = dict(capturePolicy='efficient', shadowPolicy='grouped-union')
            names = set(subject.SPEED_SOURCE_NAMES) | set(subject.selected_capture_names(policy))
            canonical = {}
            for name in names:
                target = namespace / name
                data = (name + '\n').encode()
                target.write_bytes(data)
                canonical[target.relative_to(root).as_posix()] = data
            with patch.object(subject.subprocess, 'check_output', side_effect=lambda argv: canonical[argv[-1].split(':', 1)[1]]):
                result = subject.speed_source_pins(SPEED_REF, policy, root=root)
            self.assertEqual(result, {name: hashlib.sha256(data).hexdigest() for name, data in canonical.items()})

    def test_actual_committed_row_accepts_declared_historical_lf_or_crlf_blob_but_rejects_false_identity(self):
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='historical-source-', dir=WORK) as folder:
            root = Path(folder)
            target = root / 'adapter.py'
            target.write_bytes(b'# current qualified adapter differs\n')
            canonical = b'# valid old adapter\n# committed historical identity\n'
            with patch.object(subject.subprocess, 'check_output', return_value=canonical):
                for raw in [canonical, canonical.replace(b'\n', b'\r\n')]:
                    row = dict(path=str(target), source_ref=HISTORICAL_REF,
                               bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                    self.assertEqual(subject._committed_row(row, root), hashlib.sha256(canonical).hexdigest())
                row['sha256'] = '0' * 64
                with self.assertRaisesRegex(ValueError, 'not the declared committed blob'):
                    subject._committed_row(row, root)

    def test_actual_source_pin_helper_checks_complete_domain_commit_identity_and_working_bytes(self):
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='sources-', dir=WORK) as folder:
            root = Path(folder)
            namespace = root / 'runtime/cataphract-export-speed-20261029'
            namespace.mkdir(parents=True)
            canonical = {}
            for name in subject.SPEED_SOURCE_NAMES:
                path = namespace / name
                data = (name + '\n').encode()
                path.write_bytes(data)
                canonical[path.relative_to(root).as_posix()] = data

            def git(argv):
                ref, relative = argv[-1].split(':', 1)
                self.assertEqual(ref, SPEED_REF)
                return canonical[relative]

            with patch.object(subject.subprocess, 'check_output', side_effect=git):
                expected = {name: hashlib.sha256(data).hexdigest() for name, data in canonical.items()}
                self.assertEqual(subject.speed_source_pins(SPEED_REF, root=root), expected)
                target = namespace / subject.SPEED_SOURCE_NAMES[0]
                target.write_bytes(target.read_bytes() + b'changed\n')
                with self.assertRaisesRegex(ValueError, 'Uncommitted speed continuation'):
                    subject.speed_source_pins(SPEED_REF, root=root)
            with patch.object(subject.subprocess, 'check_output') as archive:
                for bad in ['short', 'G' * 40, '1' * 39]:
                    with self.subTest(ref=bad), self.assertRaises(ValueError):
                        subject.speed_source_pins(bad, root=root)
                archive.assert_not_called()

    def test_retry_requires_recognized_failure_progress_and_clean_supervisor_cleanup(self):
        record = dict(exit_code=11, reason='memory-reserve', error=None,
                      phase_count_before=97, phase_count_after=98)
        for reason in ['memory-reserve', 'game-or-renderer', 'action-timeout']:
            self.assertTrue(subject.retry_allowed({**record, 'reason': reason}))
        changes = [dict(exit_code=0), dict(exit_code=True), dict(phase_count_after=97),
                   dict(phase_count_after=96), dict(error='unknown supervisor failure'),
                   dict(cleanupErrors=['owned cleanup failed'])]
        changes += [dict(reason=reason) for reason in ['unknown-crash', 'disk-reserve',
                    'host-scope-lost', 'owned-stop-or-72h', 'supervisor-error']]
        for change in changes:
            with self.subTest(change=change):
                self.assertFalse(subject.retry_allowed({**record, **change}))


if __name__ == '__main__':
    unittest.main()
