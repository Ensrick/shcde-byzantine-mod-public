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


class LegalReceiptTests(unittest.TestCase):
    """Synthetic schema2 consumer gates; no composed pixels or renderer proof."""
    setUp = ReceiptTests.setUp
    fixture_scope = ReceiptTests.fixture_scope
    job_argv = staticmethod(ReceiptTests.job_argv)
    authorities = ReceiptTests.authorities

    def fixture(self):
        f = ReceiptTests.fixture(self)
        value = f.value
        repeat_root = self.retained / 'original-repeat'
        repeat_root.mkdir()
        repeat = copy.deepcopy(f.manifests[0])
        repeat['directory'] = str(self.retained / 'original-repeat-synthetic-packet-root')
        repeat['phase_seconds'] = [dict(phase=96, seconds=400.), dict(phase=97, seconds=400.)]
        repeat_pin = save(repeat_root / 'manifest.json', repeat)
        value['manifests'].insert(1, repeat_pin)
        f.manifests.insert(1, repeat)
        repeat_job = copy.deepcopy(f.jobs[0])
        repeat_job.update(evidence=str(repeat_root), output=repeat['directory'])
        repeat_job['argv'] = self.job_argv(repeat_job, repeat, 'original')
        value['memory']['evidence'].insert(1, save(repeat_root / 'supervision.json', repeat_job))
        f.jobs.insert(1, repeat_job)
        archive = self.retained / 'fake-archive-repeat.zip'
        archive.write_bytes(b'Synthetic repeat archive identity only; no ZIP content claim\n')
        archive_row = dict(archive=subject.control.pin(archive), manifest=copy.deepcopy(repeat_pin))
        archive_proof = dict(schema='cat-native-proof-archive/1', passed=True,
            archive=copy.deepcopy(archive_row['archive']), manifest=copy.deepcopy(repeat_pin),
            memberCount=1280, totalBytes=15360,
            entries=[{key: row[key] for key in ['file', 'bytes', 'sha256']} for row in repeat['packets']],
            verifiedUtc='synthetic-fixture-only')
        archive_row['verification'] = save(repeat_root / 'archive-verification.json', archive_proof)
        value['proofArchives'].insert(1, archive_row)
        f.archive_proofs.insert(1, archive_proof)
        arm = dict(passed=False, packetPairs=1280, compositions=26496,
            rawOriginExtentChanges=0, rawAlphaChanges=0, rawRgbChanges=18,
            rawRgbUlpViolations=18, maximumRgbUlpDistance=16,
            rawTeamUlpViolations=0, constantTeamChanges=0, coveredDepthViolations=0,
            illegalCrossings=0, extentChanges=0, changedColourAlphaBytes=0,
            changedMaskBytes=0, changedShadowBytes=0, maximumMaskByteDifference=0,
            maximumTeamUlpDistance=1, maximumDepthDifferenceMm=1, maximumCrossingOriginalGapMm=1,
            maximumColourByteDifference=1, rawTeamChanges=8, validatedTeamPropagations=8,
            coveredDepthChanges=24, pairCrossings=6, ambiguousCompositions=6,
            normalExtentChanges=0, normalChangedColourBytes=18, normalChangedMaskBytes=6,
            normalMaximumColourByteDifference=4, normalMaximumMaskByteDifference=52)
        model = dict(schema='cat-native-variation-comparison/2', passed=False, synthetic=False,
            actualProductionDecoderCompositorAndShadow=True, productionSourceCommit=subject.control.PRODUCTION_SOURCE,
            productionSourceHashes=subject.control.PRODUCTION_HASHES, scenarios=copy.deepcopy(subject.SCENARIOS),
            manifests={role: {key: row[key] for key in ['path', 'sha256']}
                       for role, row in zip(['original', 'repeat', 'candidate'], value['manifests'])},
            originalRepeat=copy.deepcopy(arm), originalCandidate=copy.deepcopy(arm))
        strict = copy.deepcopy(f.report)
        strict.update(passed=False, changedColourBytes=18, changedMaskBytes=6,
                      maximumColourByteDifference=4, maximumMaskByteDifference=52)
        strict_path = self.retained / 'current-strict-diagnostic.json'
        strict_pin = dict(save(strict_path, strict), passed=False,
                          binary=copy.deepcopy(value['comparison']['binary']))
        strict_job = copy.deepcopy(f.invocation)
        strict_job.update(exit_code=1)
        strict_job['argv'][-1] = str(strict_path)
        value['strictComparison'] = strict_pin
        value['strictComparisonInvocation'] = save(self.retained / 'current-strict-job.json', strict_job)
        old_candidate = save(self.retained / 'historical-first-candidate.json', dict(historicalSynthetic=True))
        historical = copy.deepcopy(strict)
        historical['manifests']['right'] = {key: old_candidate[key] for key in ['path', 'sha256']}
        historical_path = self.retained / 'first-failed-strict-diagnostic.json'
        value['strictHistoricalComparison'] = dict(save(historical_path, historical), passed=False,
                                                  binary=copy.deepcopy(strict_pin['binary']))
        historical_job = copy.deepcopy(strict_job)
        historical_job['argv'][5] = old_candidate['path']
        historical_job['argv'][-1] = str(historical_path)
        value['strictHistoricalInvocation'] = save(self.retained / 'first-failed-strict-job.json', historical_job)
        model_binary = self.retained / 'synthetic-legal-comparator.dll'
        model_binary.write_bytes(b'Synthetic model2 comparator identity, never executed\n')
        # Explicit authority substitutions for portable synthetic proof files.
        # Real native comparator/failure pins are verified outside these tests.
        for name, digest in [('LEGAL_COMPARATOR_SHA256', subject.control.sha(model_binary)),
                             ('STRICT_SPEED_FAILURE_SHA256', subject.control.sha(historical_path))]:
            patcher = patch.object(subject, name, digest)
            patcher.start()
            self.addCleanup(patcher.stop)
        model_path = self.retained / 'legal-model.json'
        value['comparison'] = dict(save(model_path, model), kind='legal-original-field-reference-v1',
            qualityPassed=True, passed=False, originalRepeatPassed=False, candidatePassed=False,
            binary=subject.control.pin(model_binary))
        model_job = dict(exit_code=1, failure=None, binary=subject.control.pin(model_binary),
            argv=['dotnet', str(model_binary), '--original', value['manifests'][0]['path'],
                  '--repeat', value['manifests'][1]['path'], '--candidate', value['manifests'][2]['path'],
                  '--out', str(model_path)])
        value['comparisonInvocation'] = save(self.retained / 'legal-model-job.json', model_job)
        value['schema'] = 'cat-native-speed-qualification/2'
        f.report, f.strict, f.historical = model, strict, historical
        f.invocation, f.strict_job, f.historical_job = model_job, strict_job, historical_job
        return f

    def persist(self, f, *, report=None, manifests=None, jobs=None, strict=None, historical=None,
                invocation=None, strict_job=None, historical_job=None):
        value = copy.deepcopy(f.value)
        bodies = f.manifests if manifests is None else manifests
        for row, body in zip(value['manifests'], bodies):
            row.update(save(row['path'], body))
        model = copy.deepcopy(f.report if report is None else report)
        if report is None:
            model['manifests'] = {role: {key: row[key] for key in ['path', 'sha256']}
                                 for role, row in zip(['original', 'repeat', 'candidate'], value['manifests'])}
        ordinary = copy.deepcopy(f.strict if strict is None else strict)
        if strict is None:
            ordinary['manifests'] = {role: {key: row[key] for key in ['path', 'sha256']}
                                    for role, row in zip(['left', 'right'], [value['manifests'][0], value['manifests'][-1]])}
        old = copy.deepcopy(f.historical if historical is None else historical)
        for row, body in [(value['comparison'], model), (value['strictComparison'], ordinary),
                          (value['strictHistoricalComparison'], old),
                          (value['comparisonInvocation'], f.invocation if invocation is None else invocation),
                          (value['strictComparisonInvocation'], f.strict_job if strict_job is None else strict_job),
                          (value['strictHistoricalInvocation'], f.historical_job if historical_job is None else historical_job)]:
            row.update(save(row['path'], body))
        for row, body in zip(value['memory']['evidence'], f.jobs if jobs is None else jobs):
            row.update(save(row['path'], body))
        for index, row in enumerate(value['proofArchives']):
            row['manifest'] = copy.deepcopy(value['manifests'][index])
            proof = copy.deepcopy(f.archive_proofs[index])
            proof['manifest'] = copy.deepcopy(row['manifest'])
            proof['entries'] = [{key: item[key] for key in ['file', 'bytes', 'sha256']} for item in bodies[index]['packets']]
            proof['totalBytes'] = sum(item['bytes'] for item in bodies[index]['packets'])
            row['verification'].update(save(row['verification']['path'], proof))
        value['timing'].update(baselinePhaseSeconds=copy.deepcopy(bodies[0]['phase_seconds']),
                               candidatePhaseSeconds=copy.deepcopy(bodies[-1]['phase_seconds']))
        return value

    def test_schema2_legal_quality_accepts_honest_failed_raw_rgb_diagnostics_in_both_arms(self):
        f = self.fixture()
        with self.authorities(f):
            self.assertIs(subject.validate_speed_receipt(f.value, f.base, SPEED_REF, root=self.root), f.value)
        self.assertFalse(f.report['passed'])
        self.assertFalse(f.report['originalRepeat']['passed'])
        self.assertFalse(f.report['originalCandidate']['passed'])
        self.assertEqual(f.report['originalCandidate']['normalMaximumMaskByteDifference'], 52)
        self.assertEqual(f.report['originalCandidate']['maximumMaskByteDifference'], 0)
        self.assertNotEqual(f.historical['manifests']['right'], f.strict['manifests']['right'])

    def test_model_diagnostic_mixed_and_all_pass_statuses_keep_actual_job_exit_and_metadata(self):
        f = self.fixture()
        for repeat_passed, candidate_passed in [(True, False), (False, True), (True, True)]:
            with self.subTest(repeat=repeat_passed, candidate=candidate_passed):
                report = copy.deepcopy(f.report)
                for key, passed in [('originalRepeat', repeat_passed), ('originalCandidate', candidate_passed)]:
                    if passed:
                        report[key].update(passed=True, rawRgbUlpViolations=0, maximumRgbUlpDistance=1)
                report['passed'] = repeat_passed and candidate_passed
                invocation = {**f.invocation, 'exit_code': 0 if report['passed'] else 1}
                value = self.persist(f, report=report, invocation=invocation)
                value['comparison'].update(passed=report['passed'], originalRepeatPassed=repeat_passed,
                                           candidatePassed=candidate_passed)
                with self.authorities(f):
                    self.assertIs(subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root), value)

    def test_every_legal_identity_violation_and_native_or_final_bound_refuses_both_arms(self):
        f = self.fixture()
        zeros = ['rawOriginExtentChanges', 'rawAlphaChanges', 'rawTeamUlpViolations', 'constantTeamChanges',
                 'coveredDepthViolations', 'illegalCrossings', 'extentChanges', 'changedColourAlphaBytes',
                 'changedMaskBytes', 'changedShadowBytes', 'maximumMaskByteDifference']
        bounded = ['maximumTeamUlpDistance', 'maximumDepthDifferenceMm',
                   'maximumCrossingOriginalGapMm', 'maximumColourByteDifference']
        for key in ['originalRepeat', 'originalCandidate']:
            for field, bad in [(name, bad) for name in zeros for bad in [1, False, 0.0]] + \
                              [(name, bad) for name in bounded for bad in [2, -1, True, 1.0]] + \
                              [('packetPairs', 1279), ('packetPairs', 1280.0),
                               ('compositions', 26495), ('compositions', 26496.0)]:
                with self.subTest(arm=key, field=field, bad=bad):
                    arm = {**f.report[key], field: bad}
                    with self.assertRaises(ValueError):
                        subject._legal_arm(arm)

    def test_team_endpoints_unpropagated_changes_and_noninteger_diagnostics_never_receive_an_exception(self):
        f = self.fixture()
        for name in ['originalRepeat', 'originalCandidate']:
            for change in [dict(rawTeamChanges=8, validatedTeamPropagations=7),
                           dict(rawTeamChanges=-1, validatedTeamPropagations=-1),
                           dict(rawTeamChanges=True, validatedTeamPropagations=True),
                           dict(constantTeamChanges=1), dict(rawTeamUlpViolations=1),
                           dict(coveredDepthChanges=True), dict(pairCrossings=-1),
                           dict(rawRgbUlpViolations=-1), dict(maximumRgbUlpDistance=16.0)]:
                with self.subTest(arm=name, change=change), self.assertRaises(ValueError):
                    subject._legal_arm({**f.report[name], **change})

    def test_reported_model_status_is_not_relabelled_as_quality_status(self):
        f = self.fixture()
        for change in [dict(passed=True), dict(passed=0), dict(rawRgbUlpViolations=0),
                       dict(maximumRgbUlpDistance=1)]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'raw-RGB diagnostic verdict'):
                subject._legal_arm({**f.report['originalCandidate'], **change})
        for field, bad in [('qualityPassed', False), ('passed', True), ('passed', 0),
                           ('originalRepeatPassed', True), ('candidatePassed', True),
                           ('kind', 'strict-final-output-with-original-repeat-controls')]:
            with self.subTest(metadata=field):
                value = self.persist(f)
                value['comparison'][field] = bad
                with self.assertRaises(ValueError):
                    subject._legal_gate(value, self.root)

    def test_final_mask_byte_one_or_rgb_two_are_rejected_at_consumer_report_boundary_not_renderer_proof(self):
        f = self.fixture()
        for field, bad in [('changedMaskBytes', 1), ('maximumMaskByteDifference', 1),
                           ('changedColourAlphaBytes', 1), ('extentChanges', 1),
                           ('maximumColourByteDifference', 2)]:
            with self.subTest(field=field):
                report = copy.deepcopy(f.report)
                report['originalCandidate'][field] = bad
                value = self.persist(f, report=report)
                with self.assertRaisesRegex(ValueError, 'Legal-reference'):
                    subject._legal_gate(value, self.root)

    def test_legal_model_production_source_domain_and_each_of_three_manifest_roles_are_pinned(self):
        f = self.fixture()
        for field, bad in [('schema', 'cat-native-variation-comparison/1'), ('synthetic', True),
                           ('actualProductionDecoderCompositorAndShadow', False),
                           ('productionSourceCommit', '0' * 40), ('productionSourceHashes', {}), ('scenarios', [])]:
            with self.subTest(field=field):
                value = self.persist(f, report={**f.report, field: bad})
                with self.assertRaisesRegex(ValueError, 'pinned legal-reference model'):
                    subject._legal_gate(value, self.root)
        for role in ['original', 'repeat', 'candidate']:
            with self.subTest(role=role):
                report = copy.deepcopy(f.report)
                report['manifests'][role]['sha256'] = '0' * 64
                value = self.persist(f, report=report)
                with self.assertRaisesRegex(ValueError, 'manifest role differs'):
                    subject._legal_gate(value, self.root)

    def test_three_independent_corpora_and_middle_original_control_source_domain_are_required(self):
        f = self.fixture()
        for rows in [f.value['manifests'][:2], list(reversed(f.value['manifests'])),
                     [f.value['manifests'][0], f.value['manifests'][0], f.value['manifests'][2]]]:
            with self.subTest(rows=rows):
                value = self.persist(f)
                value['manifests'] = rows
                with self.authorities(f), self.assertRaises(ValueError):
                    subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)
        for operation in ['same-directory', 'missing-source', 'wrong-source-ref', 'missing-packet']:
            with self.subTest(operation=operation):
                manifests = copy.deepcopy(f.manifests)
                if operation == 'same-directory':
                    manifests[1]['directory'] = manifests[0]['directory']
                elif operation == 'missing-source':
                    manifests[1]['executed'].pop()
                elif operation == 'wrong-source-ref':
                    manifests[1]['executed'][0]['source_ref'] = HISTORICAL_REF
                else:
                    manifests[1]['packets'].pop()
                value = self.persist(f, manifests=manifests)
                with self.authorities(f), self.assertRaises(ValueError):
                    subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)

    def test_original_repeat_resource_job_and_archive_proof_cannot_be_omitted_or_relabelled(self):
        f = self.fixture()
        for field in ['memory', 'proofArchives']:
            value = self.persist(f)
            if field == 'memory':
                value['memory']['evidence'].pop(1)
            else:
                value['proofArchives'].pop(1)
            with self.subTest(missing=field), self.authorities(f), self.assertRaises(ValueError):
                subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)
        for field, bad in [('affinity', 20480), ('minimum_processAvailableCommit', 4 * subject.GIB - 1),
                           ('minimum_systemAvailableCommit', 4 * subject.GIB - 1),
                           ('initialMemory', dict(scopeProcessCount=4))]:
            jobs = copy.deepcopy(f.jobs)
            jobs[1][field] = bad
            value = self.persist(f, jobs=jobs)
            with self.subTest(job_field=field), self.authorities(f), self.assertRaises(ValueError):
                subject._supervision_gate(value, f.manifests, self.root)
        value = self.persist(f)
        value['proofArchives'][1]['manifest'] = copy.deepcopy(value['manifests'][0])
        with self.assertRaisesRegex(ValueError, 'archive role differs'):
            subject._archive_gate(value, f.manifests, self.root)
        value = self.persist(f)
        proof = {**f.archive_proofs[1], 'passed': False}
        row = value['proofArchives'][1]['verification']
        row.update(save(row['path'], proof))
        with self.assertRaisesRegex(ValueError, 'verification differs'):
            subject._archive_gate(value, f.manifests, self.root)

    def test_schema2_timing_is_original_a_versus_candidate_c_and_not_the_repeat(self):
        f = self.fixture()
        self.assertEqual([row['seconds'] for row in f.manifests[1]['phase_seconds']], [400., 400.])
        subject._timing_gate(f.value, f.manifests)
        manifests = copy.deepcopy(f.manifests)
        for row in manifests[2]['phase_seconds']:
            row['seconds'] = 96.
        value = self.persist(f, manifests=manifests)
        with self.assertRaisesRegex(ValueError, 'did not improve'):
            subject._timing_gate(value, manifests)

    def test_current_strict_diagnostic_must_exactly_match_all_five_model_normal_output_counters(self):
        f = self.fixture()
        for field in ['normalExtentChanges', 'normalChangedColourBytes', 'normalChangedMaskBytes',
                      'normalMaximumColourByteDifference', 'normalMaximumMaskByteDifference']:
            with self.subTest(field=field):
                report = copy.deepcopy(f.report)
                report['originalCandidate'][field] += 1
                value = self.persist(f, report=report)
                with self.assertRaisesRegex(ValueError, 'ordinary output differs from strict diagnostic'):
                    subject._legal_gate(value, self.root)
        for field, bad in [('passed', True), ('passed', 0), ('packetPairs', 1279),
                           ('productionSourceCommit', '0' * 40), ('changedColourAlphaBytes', 1)]:
            with self.subTest(strict_field=field):
                value = self.persist(f, strict={**f.strict, field: bad})
                with self.assertRaises(ValueError):
                    subject._legal_gate(value, self.root)
        value = self.persist(f)
        value['strictComparison']['passed'] = True
        with self.assertRaisesRegex(ValueError, 'ordinary strict diagnostic status'):
            subject._legal_gate(value, self.root)

    def test_model_and_both_strict_jobs_preserve_exact_exit_failure_binary_and_input_roles(self):
        f = self.fixture()
        for name in ['invocation', 'strict_job', 'historical_job']:
            original = getattr(f, name)
            cases = [{**original, 'exit_code': 0}, {**original, 'exit_code': True},
                     {**original, 'failure': 'injected-failure'}, {**original, 'argv': original['argv'][:-1]},
                     {**original, 'binary': {**original['binary'], 'sha256': '0' * 64}}]
            wrong_role = copy.deepcopy(original)
            wrong_role['argv'][3] = f.value['manifests'][1]['path']
            cases.append(wrong_role)
            for index, job in enumerate(cases):
                with self.subTest(job=name, index=index):
                    value = self.persist(f, **{name: job})
                    with self.assertRaises(AssertionError):
                        subject._legal_gate(value, self.root)
        value = self.persist(f)
        binary = Path(value['comparison']['binary']['path'])
        binary.write_bytes(binary.read_bytes() + b'replacement\n')
        replacement = subject.control.pin(binary)
        invocation = {**f.invocation, 'binary': replacement}
        value = self.persist(f, invocation=invocation)
        value['comparison']['binary'] = replacement
        with self.assertRaises(AssertionError):
            subject._legal_gate(value, self.root)

    def test_fixed_first_strict_failure_and_historical_candidate_remain_immutable_honest_evidence(self):
        f = self.fixture()
        for key in ['strictComparison', 'strictComparisonInvocation',
                    'strictHistoricalComparison', 'strictHistoricalInvocation']:
            with self.subTest(missing=key):
                value = self.persist(f)
                del value[key]
                with self.assertRaises((ValueError, KeyError)):
                    subject._legal_gate(value, self.root)
        for change in [dict(passed=True), dict(sha256='0' * 64)]:
            with self.subTest(change=change):
                value = self.persist(f)
                value['strictHistoricalComparison'].update(change)
                with self.assertRaisesRegex(ValueError, 'fixed first strict speed failure'):
                    subject._legal_gate(value, self.root)
        value = self.persist(f, historical={**f.historical, 'changedColourBytes': 19})
        with self.assertRaisesRegex(ValueError, 'fixed first strict speed failure'):
            subject._legal_gate(value, self.root)
        value = self.persist(f, historical={**f.historical, 'passed': True})
        with patch.object(subject, 'STRICT_SPEED_FAILURE_SHA256', value['strictHistoricalComparison']['sha256']), \
             self.assertRaisesRegex(ValueError, 'ordinary strict diagnostic status'):
            subject._legal_gate(value, self.root)
        value = self.persist(f)
        old_candidate = Path(f.historical['manifests']['right']['path'])
        old_candidate.write_bytes(old_candidate.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'Historical strict manifest changed'):
            subject._legal_gate(value, self.root)


class ControllerEntrypointTests(unittest.TestCase):
    """Actual public entry points, with proof/OS authority seams and no child."""
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix='controller-entry-', dir=WORK)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.retained = self.root / '_work'
        self.bank = self.retained / 'synthetic-bank'
        self.runs = self.retained / 'synthetic-runs'
        self.run_root = self.runs / 'public-entry-test'
        self.bank.mkdir(parents=True)
        (self.bank / 'STOP').write_bytes(b'Keep synthetic legacy producer stopped\n')
        save(self.bank / 'execution_policy_ledger.json', dict(syntheticProtectedLedger=True))
        self.protected = {name: subject.control.pin(self.bank / name)
                          for name in ['STOP', 'execution_policy_ledger.json']}
        self.frozen = self.root / 'synthetic-frozen-inputs'
        self.frozen.mkdir()
        save(self.frozen / 'inputs.json', dict(actions=[dict(action='action_' + str(index), phases=1)
                                                       for index in range(17)]))
        base = save(self.retained / 'base.json', dict(schema='cat-low-memory-native-qualification/3'))
        speed = save(self.retained / 'speed.json', dict(schema='cat-native-speed-qualification/2'))
        self.args = types.SimpleNamespace(bank=str(self.bank), run_root=str(self.run_root), source_ref=SPEED_REF,
            qualification=base['path'], qualification_sha256=base['sha256'], speed_qualification=speed['path'],
            speed_qualification_sha256=speed['sha256'], admission_timeout=0)
        self.quality = dict(schema='cat-native-speed-qualification/2', implementation=subject.IMPLEMENTATION,
            policy=dict(affinity=20480, exrCodec='NONE', capturePolicy='bulk', threads=2, samples=64))
        self.samples = []

        def snapshot():
            # Host scope is adequate and both commit budgets meet admission;
            # physical9GiB deliberately falls short of the10GiB requirement.
            value = dict(scopeProcessCount=510, availablePhysical=9 * subject.GIB,
                         processAvailableCommit=14 * subject.GIB, systemAvailableCommit=14 * subject.GIB)
            self.samples.append(value)
            return value

        self.probe = types.SimpleNamespace(startup=dict(syntheticProbe=True), snapshot=snapshot)

    @contextmanager
    def boundaries(self):
        # The actual constructor, main, run, _attempt and _admit remain intact.
        # Only proof/OS factories and external PowerShell storage work are seams.
        with patch.object(subject.control, 'WORK', self.retained), patch.object(subject, 'RUNS', self.runs), \
             patch.object(subject.reference, 'FROZEN', self.frozen), \
             patch.object(subject, 'qualified_speed', return_value=self.quality), \
             patch.object(subject, 'speed_source_pins', return_value={'synthetic/source.py': 'test-only'}), \
             patch.object(subject.control, 'source_pins', return_value={}), \
             patch.object(subject.legacy, 'Windows', return_value=types.SimpleNamespace(processes=lambda: [])), \
             patch.object(subject, 'MemoryProbe', return_value=self.probe), \
             patch.object(subject.SpeedController, '_storage', return_value=None), \
             patch.object(subject.subprocess, 'Popen', side_effect=AssertionError('No child may start before admission')) as child:
            yield child
            child.assert_not_called()

    def assert_refused_at_actual_admission(self):
        admission = subject.control.read(self.run_root / 'ADMISSION.json')
        self.assertEqual(admission['memory']['scopeProcessCount'], 510)
        self.assertEqual(admission['memory']['availablePhysical'], 9 * subject.GIB)
        self.assertEqual(admission['stableSamples'], 0)
        self.assertEqual(len(self.samples), 2)  # Startup visibility check, then actual admission.
        state = subject.control.read(self.run_root / 'STATE.json')
        self.assertEqual(state['state'], 'ADMISSION_WAIT_EXPIRED')
        self.assertIn('admission wait expired', state['waitReason'])
        self.assertNotIn('error', state)
        self.assertFalse((self.bank / 'LOW_MEMORY_WRITER_LOCK.json').exists())
        for name, before in self.protected.items():
            self.assertEqual(subject.control.pin(self.bank / name), before)

    def test_actual_public_main_constructs_controller_and_reaches_explicit_admission_boundary(self):
        argv = ['continue_speed.py']
        for name in ['bank', 'run_root', 'source_ref', 'qualification', 'qualification_sha256',
                     'speed_qualification', 'speed_qualification_sha256', 'admission_timeout']:
            argv += ['--' + name.replace('_', '-'), str(getattr(self.args, name))]
        with self.boundaries(), patch.object(sys, 'argv', argv):
            subject.main()
        self.assert_refused_at_actual_admission()

    def test_actual_constructed_controller_retains_callable_run_and_uses_real_admission_guard(self):
        with self.boundaries():
            controller = subject.SpeedController(self.args)
            self.assertTrue(callable(controller.run), 'A path attribute must never shadow the public run method')
            controller.run()
        self.assert_refused_at_actual_admission()

    def test_controller_and_bank_exporter_self_attributes_cannot_shadow_their_methods(self):
        for filename, class_name in [('continue_speed.py', 'SpeedController'), ('speed_driver.py', 'BankExporter')]:
            with self.subTest(class_name=class_name):
                tree = ast.parse((HERE / filename).read_text(encoding='utf-8'))
                cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
                methods = {node.name for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
                attributes = {node.attr for node in ast.walk(cls) if isinstance(node, ast.Attribute)
                              and isinstance(node.ctx, ast.Store) and isinstance(node.value, ast.Name)
                              and node.value.id == 'self'}
                self.assertEqual(methods & attributes, set(), 'Instance data shadows methods: ' + class_name)


class MeasuredAdmissionTests(unittest.TestCase):
    """Pure raw-trace calibration and admission predicates, never native launch."""
    setUp = ReceiptTests.setUp
    job_argv = staticmethod(ReceiptTests.job_argv)
    authorities = ReceiptTests.authorities
    PEAK = 4797587456

    def fixture(self):
        f = LegalReceiptTests.fixture(self)
        f.jobs[-1].update(action='lance_walk', phases=[96, 97], samples=3, maximum_peak_ws=self.PEAK)
        summary = f.value['memory']['evidence'][-1]
        summary.update(save(summary['path'], f.jobs[-1]))
        f.samples_path = Path(summary['path']).parent / 'samples.jsonl'
        f.samples = [dict(seconds=index / 10, child=dict(peak_ws=peak))
                     for index, peak in enumerate([subject.GIB, self.PEAK, self.PEAK])]
        self.write_samples(f.samples_path, f.samples)
        f.calibration = subject.measured_action_admission(summary, f.value['manifests'][-1], root=self.root)
        f.value['memory']['measuredActionAdmission'] = copy.deepcopy(f.calibration)
        return f

    @staticmethod
    def write_samples(path, rows):
        Path(path).write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')

    def reset(self, f, *, job=None, rows=None):
        value = copy.deepcopy(f.value)
        summary = value['memory']['evidence'][-1]
        summary.update(save(summary['path'], f.jobs[-1] if job is None else job))
        self.write_samples(f.samples_path, f.samples if rows is None else rows)
        return value

    def test_measured_peak_derives_exact_conservative_canonical_admission_and_validates_full_receipt(self):
        f = self.fixture()
        quantum = subject.GIB // 2
        expected_bytes = ((self.PEAK + 5 * subject.GIB + quantum - 1) // quantum) * quantum
        self.assertEqual(expected_bytes, 19 * subject.GIB // 2)
        self.assertEqual(f.calibration, dict(action='lance_walk', peakResidentBytes=self.PEAK,
            physicalReserveGiB=4, extraMarginGiB=1, roundingGiB=.5, admissionPhysicalGiB=9.5,
            samples=subject.control.pin(f.samples_path)))
        with self.authorities(f):
            self.assertIs(subject.validate_speed_receipt(f.value, f.base, SPEED_REF, root=self.root), f.value)

    def test_half_gib_rounding_uses_integer_bytes_at_exact_boundary_and_one_byte_above(self):
        f = self.fixture()
        for peak, expected in [(9 * subject.GIB // 2, 9.5), (9 * subject.GIB // 2 + 1, 10.)]:
            with self.subTest(peak=peak):
                job = {**f.jobs[-1], 'maximum_peak_ws': peak}
                rows = [dict(child=dict(peak_ws=peak)) for _ in range(3)]
                value = self.reset(f, job=job, rows=rows)
                calibration = subject.measured_action_admission(value['memory']['evidence'][-1],
                    value['manifests'][-1], root=self.root)
                self.assertEqual(calibration['admissionPhysicalGiB'], expected)

    def test_closed_action_domain_summary_peak_count_and_retained_source_pins_are_required(self):
        f = self.fixture()
        cases = [('schema', 'wrong'), ('state', 'STOPPED_OR_FAILED'), ('exit_code', 1), ('exit_code', False),
                 ('reason', 'memory-reserve'), ('error', 'injected'), ('executedUnchanged', False),
                 ('closedProfileManifest', False), ('action', 'mace_walk'), ('phases', [96]),
                 ('evidence', str(self.retained / 'wrong-evidence')),
                 ('output', str(self.retained / 'wrong-output')),
                 ('samples', 2), ('samples', 3.0), ('samples', True), ('samples', 0), ('samples', 20001),
                 ('maximum_peak_ws', self.PEAK - 1), ('maximum_peak_ws', float(self.PEAK)),
                 ('maximum_peak_ws', True), ('maximum_peak_ws', 0)]
        for field, bad in cases:
            with self.subTest(field=field, bad=bad):
                value = self.reset(f, job={**f.jobs[-1], field: bad})
                with self.assertRaises(ValueError):
                    subject.measured_action_admission(value['memory']['evidence'][-1], value['manifests'][-1], root=self.root)
        value = self.reset(f)
        row = {**value['memory']['evidence'][-1], 'sha256': '0' * 64}
        with self.assertRaisesRegex(ValueError, 'pin changed'):
            subject.measured_action_admission(row, value['manifests'][-1], root=self.root)
        outside = save(self.root / 'outside-retained-manifest.json', f.manifests[-1])
        with self.assertRaisesRegex(ValueError, 'outside disposable'):
            subject.measured_action_admission(value['memory']['evidence'][-1], outside, root=self.root)
        wrong = copy.deepcopy(f.manifests[-1])
        wrong['scenarios'] = []
        manifest = save(value['manifests'][-1]['path'], wrong)
        with self.assertRaisesRegex(ValueError, 'action/domain/evidence differs'):
            subject.measured_action_admission(value['memory']['evidence'][-1], manifest, root=self.root)

    def test_raw_trace_is_positive_integer_bounded_count_and_peak_evidence_and_cannot_be_replaced(self):
        f = self.fixture()
        cases = [[], f.samples[:2]]
        cases += [[dict(child=dict(peak_ws=value)) for _ in range(3)]
                  for value in [True, float(self.PEAK), 0, -1, self.PEAK + 1]]
        cases.append([{}])
        for index, rows in enumerate(cases):
            with self.subTest(index=index):
                value = self.reset(f, rows=rows)
                with self.assertRaises((ValueError, KeyError)):
                    subject.measured_action_admission(value['memory']['evidence'][-1], value['manifests'][-1], root=self.root)
        value = self.reset(f)
        f.samples_path.write_text('{' + ' ' * (128 * 1024) + '\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'line exceeds bound'):
            subject.measured_action_admission(value['memory']['evidence'][-1], value['manifests'][-1], root=self.root)
        # A different valid trace with the same maximum still has a different
        # retained sample pin and cannot reuse the old calibration dictionary.
        value = self.reset(f, rows=list(reversed(f.samples)))
        with self.assertRaisesRegex(ValueError, 'pinned native derivation'):
            subject._measured_admission_gate(value, self.root)

    def test_canonical_action_reserve_margin_rounding_admission_types_and_sample_pin_are_recomputed(self):
        f = self.fixture()
        cases = [('action', 'mace_walk'), ('peakResidentBytes', self.PEAK - 1),
                 ('peakResidentBytes', float(self.PEAK)), ('physicalReserveGiB', 3),
                 ('extraMarginGiB', .5), ('extraMarginGiB', True), ('roundingGiB', .25),
                 ('admissionPhysicalGiB', 9.), ('admissionPhysicalGiB', float('nan')),
                 ('samples', {**f.calibration['samples'], 'path': str(self.retained / 'unrelated.jsonl')}),
                 ('samples', {**f.calibration['samples'], 'sha256': '0' * 64})]
        for field, bad in cases:
            with self.subTest(field=field, bad=bad):
                value = self.reset(f)
                value['memory']['measuredActionAdmission'][field] = bad
                with self.assertRaises(ValueError):
                    subject._measured_admission_gate(value, self.root)

    def test_runtime_calibration_is_only_for_lance_and_legacy_unknown_actions_keep_ten_gib(self):
        f = self.fixture()
        quality = f.value
        sample = dict(scopeProcessCount=510, availablePhysical=int(9.6 * subject.GIB),
                      processAvailableCommit=14 * subject.GIB, systemAvailableCommit=14 * subject.GIB)
        self.assertEqual(subject.physical_admission_gib(quality, 'lance_walk'), 9.5)
        self.assertTrue(subject.action_admission_ready(sample, [], 'lance_walk', quality))
        self.assertFalse(subject.action_admission_ready({**sample, 'availablePhysical': int(9.4 * subject.GIB)}, [], 'lance_walk', quality))
        threshold = 19 * subject.GIB // 2
        self.assertTrue(subject.action_admission_ready({**sample, 'availablePhysical': threshold}, [], 'lance_walk', quality))
        self.assertFalse(subject.action_admission_ready({**sample, 'availablePhysical': threshold - 1}, [], 'lance_walk', quality))
        for action in ['mace_walk', 'unknown', 'lance_canter']:
            with self.subTest(action=action):
                self.assertEqual(subject.physical_admission_gib(quality, action), 10)
                self.assertFalse(subject.action_admission_ready(sample, [], action, quality))
        legacy = copy.deepcopy(quality)
        del legacy['memory']['measuredActionAdmission']
        self.assertEqual(subject.physical_admission_gib(legacy, 'lance_walk'), 10)
        self.assertFalse(subject.action_admission_ready(sample, [], 'lance_walk', legacy))
        self.assertEqual(subject.physical_admission_gib({}, 'lance_walk'), 10)

    def test_commit_admission_scope_conflicts_and_all_three_hard_stop_reserves_remain_unchanged(self):
        f = self.fixture()
        sample = dict(scopeProcessCount=510, availablePhysical=int(9.6 * subject.GIB),
                      processAvailableCommit=13 * subject.GIB, systemAvailableCommit=13 * subject.GIB)
        self.assertTrue(subject.action_admission_ready(sample, [], 'lance_walk', f.value))
        for key in ['processAvailableCommit', 'systemAvailableCommit']:
            for low in [int(12.9 * subject.GIB), 13 * subject.GIB - 1]:
                with self.subTest(field=key, low=low):
                    self.assertFalse(subject.action_admission_ready({**sample, key: low}, [], 'lance_walk', f.value))
        self.assertFalse(subject.action_admission_ready(sample, ['foreign-renderer'], 'lance_walk', f.value))
        self.assertFalse(subject.action_admission_ready({**sample, 'scopeProcessCount': 99}, [], 'lance_walk', f.value))
        floors = {key: 4 * subject.GIB for key in ['availablePhysical', 'processAvailableCommit', 'systemAvailableCommit']}
        self.assertEqual(subject.profile_run.reserve_reasons(floors), [])
        for key in floors:
            with self.subTest(hard_stop=key):
                self.assertEqual(subject.profile_run.reserve_reasons({**floors, key: 4 * subject.GIB - 1}), [key])

    def test_optional_calibration_does_not_rewrite_historical_native_job_admission_or_stop_floors(self):
        f = self.fixture()
        for field, key, amount in [('admissionBytes', 'physical', 19 * subject.GIB // 2),
                                   ('admissionBytes', 'processCommit', 12 * subject.GIB),
                                   ('floorsBytes', 'physical', 3 * subject.GIB)]:
            with self.subTest(field=field, key=key):
                job = copy.deepcopy(f.jobs[-1])
                job[field][key] = amount
                value = self.reset(f, job=job)
                with self.authorities(f), self.assertRaisesRegex(ValueError, 'Native resource policy differs'):
                    subject.validate_speed_receipt(value, f.base, SPEED_REF, root=self.root)

    def controller_entry_fixture(self, calibration, action, timeout):
        entry = ControllerEntrypointTests('test_actual_public_main_constructs_controller_and_reaches_explicit_admission_boundary')
        entry.setUp()
        self.addCleanup(entry.doCleanups)
        entry.quality['memory'] = dict(measuredActionAdmission=copy.deepcopy(calibration))
        entry.args.admission_timeout = timeout
        catalog = subject.control.read(entry.frozen / 'inputs.json')
        catalog['actions'][0]['action'] = action
        save(entry.frozen / 'inputs.json', catalog)

        def snapshot():
            sample = dict(scopeProcessCount=510, availablePhysical=int(9.6 * subject.GIB),
                          processAvailableCommit=14 * subject.GIB, systemAvailableCommit=14 * subject.GIB)
            entry.samples.append(sample)
            return sample

        entry.probe.snapshot = snapshot
        argv = ['continue_speed.py']
        for name in ['bank', 'run_root', 'source_ref', 'qualification', 'qualification_sha256',
                     'speed_qualification', 'speed_qualification_sha256', 'admission_timeout']:
            argv += ['--' + name.replace('_', '-'), str(getattr(entry.args, name))]
        return entry, argv

    def test_actual_public_controller_lance_calibration_reaches_only_mock_popen_after_three_stable_samples(self):
        f = self.fixture()
        entry, argv = self.controller_entry_fixture(f.calibration, 'lance_walk', 10)
        closed = []
        owned_job = types.SimpleNamespace(close=lambda: closed.append(True))
        # No child exists: the explicit sentinel is raised before Popen can
        # return, then handled by the actual supervisor failure/cleanup path.
        with entry.boundaries(), patch.object(sys, 'argv', argv), \
             patch.object(subject.time, 'sleep', return_value=None), \
             patch.object(subject.profile_run, 'OwnedJob', return_value=owned_job), \
             patch.object(subject.subprocess, 'Popen', side_effect=RuntimeError('Synthetic Popen boundary reached')) as child:
            subject.main()
            child.assert_called_once()
        admission = subject.control.read(entry.run_root / 'ADMISSION.json')
        self.assertEqual(admission['action'], 'lance_walk')
        self.assertEqual(admission['admissionPhysicalGiB'], 9.5)
        self.assertEqual(admission['stableSamples'], 3)
        self.assertEqual(len(entry.samples), 5)  # Startup, stable3, fresh post-storage observation.
        supervision = subject.control.read(entry.run_root / 'attempt_0001/SUPERVISION.json')
        self.assertEqual(supervision['reason'], 'supervisor-error')
        self.assertIn('Synthetic Popen boundary reached', supervision['error'])
        self.assertIsNone(supervision['exit_code'])
        self.assertEqual(subject.control.read(entry.run_root / 'STATE.json')['state'], 'UNKNOWN_OR_ZERO_PROGRESS_STOPPED')
        self.assertEqual(closed, [True])
        self.assertFalse((entry.bank / 'LOW_MEMORY_WRITER_LOCK.json').exists())
        for name, before in entry.protected.items():
            self.assertEqual(subject.control.pin(entry.bank / name), before)

    def test_actual_public_controller_unknown_action_at_nine_point_six_gib_stays_below_legacy_admission(self):
        f = self.fixture()
        entry, argv = self.controller_entry_fixture(f.calibration, 'mace_walk', 0)
        with entry.boundaries(), patch.object(sys, 'argv', argv), \
             patch.object(subject.time, 'sleep', return_value=None), \
             patch.object(subject.subprocess, 'Popen', side_effect=AssertionError('No unknown-action child')) as child:
            subject.main()
        child.assert_not_called()
        admission = subject.control.read(entry.run_root / 'ADMISSION.json')
        self.assertEqual(admission['action'], 'mace_walk')
        self.assertEqual(admission['admissionPhysicalGiB'], 10)
        self.assertEqual(admission['stableSamples'], 0)
        self.assertFalse((entry.bank / 'LOW_MEMORY_WRITER_LOCK.json').exists())
        self.assertEqual(subject.control.read(entry.run_root / 'STATE.json')['state'], 'ADMISSION_WAIT_EXPIRED')
        for name, before in entry.protected.items():
            self.assertEqual(subject.control.pin(entry.bank / name), before)


class ControllerRecoveryTests(unittest.TestCase):
    """Real controller loop/admission/supervision; only OS/proof/native-child seams."""
    setUp = ControllerEntrypointTests.setUp

    @contextmanager
    def recovery_boundaries(self, *, guard='memory-reserve', sentinel_second=True,
                            native_exit=None, progress=False):
        self.args.admission_timeout = 7200
        clock = types.SimpleNamespace(now=0.)
        children, jobs, sleeps, running_states = [], [], [], []

        class Child:
            pid, _handle = 700, 5
            code = None

            def poll(child):
                return child.code

            def wait(child, timeout):
                return child.code

            def terminate(child):
                child.code = 1

        class Job:
            def __init__(job):
                job.child = None
                jobs.append(job)

            def assign(job, child):
                job.child = child

            def close(job):
                if job.child is not None and job.child.code is None:
                    job.child.code = 0  # Actual Windows kill-on-close observation.

        def launch(*args, **kwargs):
            if sentinel_second and children:
                raise RuntimeError('Synthetic second-launch boundary reached')
            child = Child()
            child.code = native_exit
            children.append(child)
            return child

        def snapshot():
            running = children and children[-1].poll() is None
            physical = (3 if running and guard == 'memory-reserve' else 12) * subject.GIB
            sample = dict(scopeProcessCount=510, availablePhysical=physical,
                          processAvailableCommit=14 * subject.GIB, systemAvailableCommit=14 * subject.GIB)
            self.samples.append(sample)
            return sample

        def census():
            return [(701, 'blender.exe')] if (children and children[-1].poll() is None and
                                              guard == 'game-or-renderer') else []

        def counters(child):
            running_states.append(subject.control.read(self.run_root/'STATE.json'))
            if progress:
                (self.bank / 'action_0').mkdir(exist_ok=True)
                save(self.bank / 'action_0/progress.json', dict(phases_done=1,action='action_0',
                                                              producer_commit=subject.control.CORE))
            if guard == 'action-timeout':
                clock.now += 4 * 3600
            return dict(ws=5 * subject.GIB, peak_ws=5 * subject.GIB,
                        private=6 * subject.GIB, peak_commit=6 * subject.GIB)

        def sleep(seconds):
            sleeps.append(seconds)
            clock.now += seconds

        self.probe.snapshot = snapshot
        api = types.SimpleNamespace(processes=census, counters=counters,
                                    k=types.SimpleNamespace(SetProcessAffinityMask=lambda *args: True))
        with patch.object(subject.control, 'WORK', self.retained), patch.object(subject, 'RUNS', self.runs), \
             patch.object(subject.reference, 'FROZEN', self.frozen), \
             patch.object(subject, 'qualified_speed', return_value=self.quality), \
             patch.object(subject, 'speed_source_pins', return_value={'synthetic/source.py': 'test-only'}), \
             patch.object(subject.control, 'source_pins', return_value={}), \
             patch.object(subject.legacy, 'Windows', return_value=api), \
             patch.object(subject, 'MemoryProbe', return_value=self.probe), \
             patch.object(subject.SpeedController, '_storage', return_value=None), \
             patch.object(subject.profile_run, 'OwnedJob', Job), \
             patch.object(subject.subprocess, 'Popen', side_effect=launch) as child_factory, \
             patch.object(subject.shutil, 'disk_usage', return_value=types.SimpleNamespace(free=300 * subject.GIB)), \
             patch.object(subject.time, 'time', side_effect=lambda: 1000. + clock.now), \
             patch.object(subject.time, 'monotonic', side_effect=lambda: clock.now), \
             patch.object(subject.time, 'sleep', side_effect=sleep):
            yield types.SimpleNamespace(children=children, jobs=jobs, sleeps=sleeps,
                                        popen=child_factory,clock=clock,api=api,sleep=sleep,
                                        running_states=running_states)

    def assert_protected(self):
        self.assertFalse((self.bank / 'LOW_MEMORY_WRITER_LOCK.json').exists())
        for name, before in self.protected.items():
            self.assertEqual(subject.control.pin(self.bank / name), before)

    def test_actual_loop_recovers_owned_zero_exit_without_checkpoint_after_memory_guard(self):
        with self.recovery_boundaries() as f:
            subject.SpeedController(self.args).run()
            self.assertEqual(f.popen.call_count, 2)
            self.assertTrue(any(seconds > 0 for seconds in f.sleeps))
            self.assertEqual(f.running_states[0]['state'],'RUNNING_NATIVE_ACTION')
            self.assertEqual(f.running_states[0]['activeNative'],dict(action='action_0',pid=700,
                attempt=str(self.run_root/'attempt_0001')))
        first = subject.control.read(self.run_root / 'attempt_0001/SUPERVISION.json')
        self.assertEqual(first['exit_code'], 0)
        self.assertEqual(first['phase_count_before'], first['phase_count_after'])
        self.assertTrue(subject.retry_allowed(first))
        self.assertNotIn('activeNative',subject.control.read(self.run_root/'STATE.json'))
        self.assert_protected()

    def test_actual_loop_recovers_owned_zero_exit_with_forward_checkpoint_after_game_guard(self):
        with self.recovery_boundaries(guard='game-or-renderer', progress=True) as f:
            subject.SpeedController(self.args).run()
            self.assertEqual(f.popen.call_count, 2)
        first = subject.control.read(self.run_root / 'attempt_0001/SUPERVISION.json')
        self.assertGreater(first['phase_count_after'], first['phase_count_before'])
        self.assertTrue(subject.retry_allowed(first))
        self.assert_protected()

    def test_three_zero_progress_owned_interruptions_stop_for_review_instead_of_looping_forever(self):
        with self.recovery_boundaries(sentinel_second=False) as f:
            subject.SpeedController(self.args).run()
            self.assertEqual(f.popen.call_count, 3)
        state = subject.control.read(self.run_root / 'STATE.json')
        self.assertEqual(state['state'], 'GUARD_RETRY_LIMIT_REVIEW_REQUIRED')
        self.assertEqual(state['stalledGuards'], 3)
        self.assertEqual(state['stalledCheckpoint'], ['action_0', 0])
        self.assertEqual(len(list(self.run_root.glob('attempt_*/SUPERVISION.json'))), 3)
        self.assert_protected()

    def test_forward_checkpoint_resets_stalled_guard_cap(self):
        catalog = subject.control.read(self.frozen / 'inputs.json')
        catalog['actions'][0]['phases'] = 3
        save(self.frozen / 'inputs.json', catalog)
        with self.recovery_boundaries(sentinel_second=False) as f:
            launch, counters = f.popen.side_effect, f.api.counters

            def controlled_launch(*args, **kwargs):
                if len(f.children) == 4:
                    raise RuntimeError('Synthetic fifth-launch boundary reached')
                return launch(*args, **kwargs)

            def controlled_counter(child):
                if len(f.children) >= 2:
                    (self.bank / 'action_0').mkdir(exist_ok=True)
                    save(self.bank / 'action_0/progress.json', dict(phases_done=1,action='action_0',
                                                                  producer_commit=subject.control.CORE))
                return counters(child)

            f.popen.side_effect, f.api.counters = controlled_launch, controlled_counter
            subject.SpeedController(self.args).run()
            self.assertEqual(f.popen.call_count, 5)
        self.assertEqual(subject.control.read(self.run_root / 'STATE.json')['state'],
                         'UNKNOWN_OR_ZERO_PROGRESS_STOPPED')
        self.assert_protected()

    def test_native_crash_without_owned_guard_never_retries_even_nonzero(self):
        with self.recovery_boundaries(native_exit=11) as f:
            subject.SpeedController(self.args).run()
            self.assertEqual(f.popen.call_count, 1)
        record = subject.control.read(self.run_root / 'attempt_0001/SUPERVISION.json')
        self.assertIsNone(record['reason'])
        self.assertFalse(subject.retry_allowed(record))
        self.assert_protected()

    def test_native_zero_without_valid_closed_receipt_is_not_success_or_a_retry(self):
        with self.recovery_boundaries(native_exit=0) as f, self.assertRaises(FileNotFoundError):
            subject.SpeedController(self.args).run()
        self.assertEqual(f.popen.call_count, 1)
        self.assertEqual(subject.control.read(self.run_root / 'STATE.json')['state'], 'FAILED_REVIEW_REQUIRED')
        self.assert_protected()

    def test_stop_during_retry_cooldown_exits_cleanly_without_second_child(self):
        with self.recovery_boundaries() as f:
            def stopping_sleep(seconds):
                f.sleep(seconds)
                if f.children and f.children[-1].code is not None:
                    (self.run_root / 'STOP').write_bytes(b'Own synthetic stop\n')
            with patch.object(subject.time, 'sleep', side_effect=stopping_sleep):
                subject.SpeedController(self.args).run()
            self.assertEqual(f.popen.call_count, 1)
        self.assertEqual(subject.control.read(self.run_root / 'STATE.json')['state'], 'OWNED_STOP_OR_72H')
        self.assert_protected()

    def test_stop_on_third_ready_admission_sample_wins_before_native_launch(self):
        with self.recovery_boundaries() as f:
            snapshot = self.probe.snapshot
            def stopping_snapshot():
                sample = snapshot()
                if len(self.samples) == 4:  # Startup then three admission samples.
                    (self.run_root / 'STOP').write_bytes(b'Own ready-race stop\n')
                return sample
            self.probe.snapshot = stopping_snapshot
            subject.SpeedController(self.args).run()
            f.popen.assert_not_called()
        self.assertEqual(subject.control.read(self.run_root / 'ADMISSION.json')['stableSamples'], 3)
        self.assertEqual(subject.control.read(self.run_root / 'STATE.json')['state'], 'OWNED_STOP_OR_72H')
        self.assert_protected()

    def test_overall_72h_on_third_ready_sample_also_prevents_native_launch(self):
        with self.recovery_boundaries() as f:
            snapshot = self.probe.snapshot
            def expired_snapshot():
                sample = snapshot()
                if len(self.samples) == 4:
                    f.clock.now = subject.OVERALL_SECONDS
                return sample
            self.probe.snapshot = expired_snapshot
            subject.SpeedController(self.args).run()
            f.popen.assert_not_called()
        self.assertEqual(subject.control.read(self.run_root / 'STATE.json')['state'], 'OWNED_STOP_OR_72H')
        self.assert_protected()

    def test_configured_wait_expiry_on_third_ready_sample_prevents_native_launch(self):
        with self.recovery_boundaries(native_exit=11) as f:
            self.args.admission_timeout=3
            subject.SpeedController(self.args).run()
            f.popen.assert_not_called()
        self.assertEqual(subject.control.read(self.run_root/'ADMISSION.json')['stableSamples'],3)
        self.assertEqual(subject.control.read(self.run_root/'STATE.json')['state'],'ADMISSION_WAIT_EXPIRED')
        self.assert_protected()

    def test_actual_admission_can_wait_beyond_two_hours_with_sleep_and_finite_overall_bound(self):
        with self.recovery_boundaries(native_exit=11) as f:
            self.args.admission_timeout = subject.OVERALL_SECONDS
            snapshot = self.probe.snapshot
            def recovering_snapshot():
                sample = snapshot()
                if f.clock.now <= 7200:
                    sample['availablePhysical'] = 9 * subject.GIB
                return sample
            self.probe.snapshot = recovering_snapshot
            # A synthetic suspended supervisor resumes hours later; the
            # production wait still requests only two seconds per observation.
            with patch.object(subject.time, 'sleep', side_effect=lambda seconds: setattr(f.clock,'now',f.clock.now+3601)):
                subject.SpeedController(self.args).run()
            self.assertEqual(f.popen.call_count, 1)
        admission = subject.control.read(self.run_root / 'ADMISSION.json')
        self.assertGreater(admission['waitSeconds'], 7200)
        self.assertEqual(admission['stableSamples'], 3)
        self.assert_protected()

    def test_optional_physical_floor_only_raises_admission_and_records_effective_threshold(self):
        with self.recovery_boundaries() as f:
            self.args.admission_timeout = 0
            self.args.minimum_free_gib = 10.5
            snapshot = self.probe.snapshot
            def insufficient_snapshot():
                sample = snapshot();sample['availablePhysical'] = int(10.4 * subject.GIB);return sample
            self.probe.snapshot = insufficient_snapshot
            subject.SpeedController(self.args).run()
            f.popen.assert_not_called()
        admission = subject.control.read(self.run_root / 'ADMISSION.json')
        self.assertEqual(admission['admissionPhysicalGiB'], 10.5)
        self.assertEqual(admission['qualifiedAdmissionPhysicalGiB'], 10)
        self.assertEqual(admission['stableSamples'], 0)
        self.assert_protected()

    def test_optional_floor_never_lowers_qualified_calibration_and_invalid_values_refuse(self):
        with self.recovery_boundaries() as f:
            self.quality['memory'] = dict(measuredActionAdmission=dict(action='lance_walk',admissionPhysicalGiB=9.5))
            catalog = subject.control.read(self.frozen / 'inputs.json')
            catalog['actions'][0]['action'] = 'lance_walk'
            save(self.frozen / 'inputs.json', catalog)
            self.args.minimum_free_gib = .5
            self.args.admission_timeout = 0
            snapshot = self.probe.snapshot
            def low_snapshot():
                sample = snapshot();sample['availablePhysical'] = int(9.4 * subject.GIB);return sample
            self.probe.snapshot = low_snapshot
            subject.SpeedController(self.args).run()
            f.popen.assert_not_called()
            for bad in [-1., float('nan'), float('inf'), True]:
                with self.subTest(floor=bad), self.assertRaisesRegex(ValueError,'finite and nonnegative'):
                    self.args.minimum_free_gib = bad
                    subject.SpeedController(self.args)
        self.assertEqual(subject.control.read(self.run_root / 'ADMISSION.json')['admissionPhysicalGiB'], 9.5)
        self.assert_protected()

    def test_guard_racing_valid_full_receipt_verifies_closure_without_restarting_closed_action(self):
        with self.recovery_boundaries() as f:
            counters = f.api.counters
            def completing_counter(child):
                (self.bank / 'action_0').mkdir(exist_ok=True)
                save(self.bank / 'action_0/receipt.json',dict(syntheticClosedReceiptAuthority=True))
                return counters(child)
            f.api.counters = completing_counter
            def closed_authority(bank,item,qualification):
                self.assertEqual(item['action'],'action_0')
                (self.run_root / 'STOP').write_bytes(b'Synthetic stop after closure validation\n')
                return dict(receipt=dict(speed_qualification=subject.control.pin(self.args.speed_qualification)),
                            receipt_pin=subject.control.pin(bank/'action_0/receipt.json'))
            with patch.object(subject.control,'verify_closed',side_effect=closed_authority) as verify:
                subject.SpeedController(self.args).run()
                verify.assert_called_once()
            self.assertEqual(f.popen.call_count,1)
        self.assertEqual(subject.control.read(self.run_root/'STATE.json')['state'],'OWNED_STOP_OR_72H')
        self.assert_protected()

    def test_guard_racing_invalid_full_receipt_fails_for_review_instead_of_retrying(self):
        with self.recovery_boundaries() as f:
            counters = f.api.counters
            def incomplete_counter(child):
                (self.bank / 'action_0').mkdir(exist_ok=True)
                save(self.bank / 'action_0/receipt.json',dict(syntheticInvalidReceipt=True))
                return counters(child)
            f.api.counters = incomplete_counter
            with patch.object(subject.control,'verify_closed',side_effect=ValueError('Synthetic invalid closure')), \
                 self.assertRaisesRegex(ValueError,'Synthetic invalid closure'):
                subject.SpeedController(self.args).run()
            self.assertEqual(f.popen.call_count,1)
        self.assertEqual(subject.control.read(self.run_root/'STATE.json')['state'],'FAILED_REVIEW_REQUIRED')
        self.assert_protected()

    def test_action_timeout_is_an_owned_recoverable_guard_not_a_native_crash(self):
        with self.recovery_boundaries(guard='action-timeout') as f:
            subject.SpeedController(self.args).run()
            self.assertEqual(f.popen.call_count,2)
        record=subject.control.read(self.run_root/'attempt_0001/SUPERVISION.json')
        self.assertEqual(record['reason'],'action-timeout')
        self.assertEqual(record['exit_code'],0)
        self.assertTrue(subject.retry_allowed(record))
        self.assert_protected()

    def test_stop_written_during_post_admission_qualification_prevents_native_launch(self):
        with self.recovery_boundaries() as f:
            calls=[]
            def qualification(*args):
                calls.append(True)
                if len(calls)>1:
                    (self.run_root/'STOP').write_bytes(b'Own post-admission stop\n')
                return self.quality
            with patch.object(subject,'qualified_speed',side_effect=qualification):
                subject.SpeedController(self.args).run()
            f.popen.assert_not_called()
        self.assertEqual(subject.control.read(self.run_root/'STATE.json')['state'],'OWNED_STOP_OR_72H')
        self.assert_protected()

    def test_post_wait_storage_refusal_prevents_native_launch(self):
        with self.recovery_boundaries() as f:
            checks=[]
            def storage(log_root=None):
                checks.append(log_root)
                if log_root is not None:
                    raise ValueError('Synthetic storage reserve lost during wait')
            with patch.object(subject.SpeedController,'_storage',side_effect=storage), \
                 self.assertRaisesRegex(ValueError,'reserve lost during wait'):
                subject.SpeedController(self.args).run()
            f.popen.assert_not_called()
        self.assertEqual(len(checks),2)
        self.assertTrue(checks[1].is_relative_to(self.run_root/'attempt_0001'))
        self.assertEqual(subject.control.read(self.run_root/'STATE.json')['state'],'FAILED_REVIEW_REQUIRED')
        self.assert_protected()

    def test_lost_readiness_after_storage_returns_to_admission_instead_of_launching(self):
        with self.recovery_boundaries(native_exit=11) as f:
            snapshot=self.probe.snapshot
            def changed_snapshot():
                sample=snapshot()
                if len(self.samples)==5:  # First fresh post-storage check.
                    sample['availablePhysical']=9*subject.GIB
                return sample
            self.probe.snapshot=changed_snapshot
            subject.SpeedController(self.args).run()
            f.popen.assert_called_once()
        first=subject.control.read(self.run_root/'attempt_0001/PRELAUNCH_0001.json')
        second=subject.control.read(self.run_root/'attempt_0001/PRELAUNCH_0002.json')
        self.assertFalse(first['ready'])
        self.assertTrue(second['ready'])
        self.assertNotEqual(first['storageEvidence'],second['storageEvidence'])
        self.assert_protected()

    def test_normal_zero_exit_still_requires_existing_full_closure_authority(self):
        with self.recovery_boundaries(native_exit=0) as f:
            launch=f.popen.side_effect
            def completed_launch(*args,**kwargs):
                (self.bank/'action_0').mkdir(exist_ok=True)
                save(self.bank/'action_0/receipt.json',dict(syntheticValidClosedReceipt=True))
                return launch(*args,**kwargs)
            f.popen.side_effect=completed_launch
            def closed(bank,item,qualification):
                (self.run_root/'STOP').write_bytes(b'Synthetic stop after normal closure authority\n')
                return dict(receipt=dict(speed_qualification=subject.control.pin(self.args.speed_qualification)),
                            receipt_pin=subject.control.pin(bank/'action_0/receipt.json'))
            with patch.object(subject.control,'verify_closed',side_effect=closed) as verify:
                subject.SpeedController(self.args).run()
                verify.assert_called_once()
            f.popen.assert_called_once()
        record=subject.control.read(self.run_root/'attempt_0001/SUPERVISION.json')
        self.assertIsNone(record['reason'])
        self.assertFalse(subject.retry_allowed(record))
        self.assertFalse(record['owned_termination']['requested'])
        self.assert_protected()

    def test_public_cli_defaults_to_finite_72h_admission_and_optional_floor_zero(self):
        argv=['continue_speed.py']
        for name in ['bank','run_root','source_ref','qualification','qualification_sha256',
                     'speed_qualification','speed_qualification_sha256']:
            argv+=['--'+name.replace('_','-'),str(getattr(self.args,name))]
        with patch.object(sys,'argv',argv),patch.object(subject,'SpeedController') as controller:
            subject.main()
        args=controller.call_args.args[0]
        self.assertEqual(args.admission_timeout,72*3600)
        self.assertEqual(args.minimum_free_gib,0.)
        controller.return_value.run.assert_called_once()

    def test_admission_wait_cannot_be_negative_noninteger_or_exceed_overall_72h(self):
        with self.recovery_boundaries() as f:
            for bad in [-1,72*3600+1,True,1.5]:
                with self.subTest(timeout=bad),self.assertRaisesRegex(ValueError,'admission wait must be0..72h'):
                    self.args.admission_timeout=bad
                    subject.SpeedController(self.args).run()
            f.popen.assert_not_called()
        self.assertFalse(self.run_root.exists())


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

    def test_retry_requires_positive_clean_owned_termination_and_recognized_guard(self):
        record = dict(exit_code=11, reason='memory-reserve', error=None,
                      phase_count_before=97, phase_count_after=98,
                      owned_termination=dict(requested=True,childWasRunning=True,jobAssigned=True,jobClosed=True))
        for reason in ['memory-reserve', 'game-or-renderer', 'action-timeout']:
            self.assertTrue(subject.retry_allowed({**record, 'reason': reason}))
        self.assertTrue(subject.retry_allowed({**record,'exit_code':0,'phase_count_after':97}))
        changes = [dict(exit_code=True),dict(exit_code=None),
                   dict(phase_count_after=96), dict(error='unknown supervisor failure'),
                   dict(cleanupErrors=['owned cleanup failed'])]
        changes += [dict(reason=reason) for reason in ['unknown-crash', 'disk-reserve',
                    'host-scope-lost', 'owned-stop-or-72h', 'supervisor-error']]
        for change in changes:
            with self.subTest(change=change):
                self.assertFalse(subject.retry_allowed({**record, **change}))
        for key in record['owned_termination']:
            for bad in [False,1,None]:
                with self.subTest(provenance=key,bad=bad):
                    owned={**record['owned_termination'],key:bad}
                    self.assertFalse(subject.retry_allowed({**record,'owned_termination':owned}))
        self.assertFalse(subject.retry_allowed({key:value for key,value in record.items() if key!='owned_termination'}))


if __name__ == '__main__':
    unittest.main()
