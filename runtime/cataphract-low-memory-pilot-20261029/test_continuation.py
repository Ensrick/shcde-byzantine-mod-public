"""Actual continuation loop/checkpoint/refusal controls; no Blender or bank writes."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import continue_bank as control

# The production loop is tested directly. Only Blender-only Writer/Shadow import
# is substituted; rendering, bpy ownership and native-pixel parity remain untested.
stub = types.ModuleType('export_action')
stub.Writer = stub.Shadow = object
with patch.dict(sys.modules, {'export_action': stub}):
    spec = importlib.util.spec_from_file_location('cat_low_memory_full_test', HERE / 'full_driver.py')
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)


class Writer:
    def __init__(self, count):
        self.count = count
        self.rows = []
        self.flushed = False

    def add(self, slot, packet):
        if slot != self.count:
            raise ValueError('Nonsequential native slot')
        self.rows.append((slot, packet))
        self.count += 1

    def flush(self):
        self.flushed = True


class Capture:
    def __init__(self, omit=None, fail_at=None):
        self.rows = []
        self.events = []
        self.group = None
        self.omit, self.fail_at = omit, fail_at

    def snapshot(self, frame):
        if self.group is not None:
            raise ValueError('Live previous group')
        self.events.append(('snapshot', frame))

    def prepare_group(self, group):
        if self.group is not None:
            raise ValueError('Two simultaneously resident groups')
        self.group = tuple(group)
        self.events.append(('prepare', self.group))

    def batch(self, group, face):
        if tuple(group) != self.group:
            raise ValueError('Wrong resident group')
        if face == self.fail_at:
            raise RuntimeError('Injected render failure')
        self.events.append(('batch', face))
        self.rows.append(face)
        return {key: ((key, face), None, None) for key in group if key != self.omit}

    def release_group(self):
        self.events.append(('release', self.group))
        self.group = None


class Shadow:
    def packet(self, capture, native, face):
        if capture.group is not None:
            raise ValueError('Shadow emitted before group release')
        return native, face


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.keys = ['part_' + str(i) for i in range(74)]
        self.groups = control.component_groups(self.keys)
        self.shadows = {'shadow_' + str(i): 'reference_' + str(i) for i in range(6)}
        self.writers = {key: Writer(76 * 8) for key in self.keys + list(self.shadows)}

    def test_actual_loop_retains_per_key_order_across_two_resumed_phases(self):
        capture = Capture()
        self.assertEqual([len(group) for group in self.groups], [14, 30, 30])
        for phase in [76, 77]:
            self.assertEqual(driver.emit_phase(capture, self.writers, Shadow(), self.groups, self.shadows, phase, phase + .5), phase + 1)
        expected = list(range(76 * 8, 78 * 8))
        for writer in self.writers.values():
            self.assertEqual([slot for slot, packet in writer.rows], expected)
            self.assertTrue(writer.flushed)
        events = [event[0] for event in capture.events]
        self.assertEqual(events, (['snapshot'] + (['prepare'] + ['batch'] * 8 + ['release']) * 3) * 2)
        self.assertEqual(capture.rows, [])

    def test_missing_component_refuses_checkpoint(self):
        with self.assertRaisesRegex(ValueError, 'All 80 streams'):
            driver.emit_phase(Capture(omit=self.keys[0]), self.writers, Shadow(), self.groups, self.shadows, 76, 76)

    def test_render_failure_never_claims_complete_checkpoint(self):
        with self.assertRaisesRegex(RuntimeError, 'Injected'):
            driver.emit_phase(Capture(fail_at=3), self.writers, Shadow(), self.groups, self.shadows, 76, 76)
        self.assertTrue(all(not writer.flushed for writer in self.writers.values()))
        with self.assertRaises(ValueError):
            control.checkpoint_after(76, {key: writer.count for key, writer in self.writers.items()})

    def test_groups_reject_missing_duplicate_or_extra(self):
        for keys in [self.keys[:-1], self.keys + ['extra'], [self.keys[0]] * 74]:
            with self.assertRaises(ValueError):
                control.component_groups(keys)

    def test_slot_boundaries(self):
        self.assertEqual(control.slot_for(75, 7), 607)
        self.assertEqual(control.slot_for(76, 0), 608)
        for phase, face in [(-1, 0), (0, 8), (0, -1), (1.5, 0)]:
            with self.assertRaises(ValueError):
                control.slot_for(phase, face)

    def test_checkpoint_requires_all80_complete(self):
        counts = {str(i): 616 for i in range(80)}
        self.assertEqual(control.checkpoint_after(76, counts), 77)
        for bad in [{**counts, '0': 615}, {**counts, '0': 617}, {key: value for key, value in list(counts.items())[:-1]}]:
            with self.assertRaises(ValueError):
                control.checkpoint_after(76, bad)

    def test_retry_only_recognized_failure_with_forward_phase_progress(self):
        for reason in ['memory-reserve', 'game-or-renderer', 'action-timeout']:
            self.assertEqual(control.retry_reason(reason, 204, 205, 1), reason)
            self.assertIsNone(control.retry_reason(reason, 204, 204, 1))
            self.assertIsNone(control.retry_reason(reason, 204, 203, 1))
            self.assertIsNone(control.retry_reason(reason, 204, 205, 0))
        for reason in [None, 'unknown-crash', 'stop-requested', 'disk-reserve', 'legacy-stop-changed']:
            self.assertIsNone(control.retry_reason(reason, 204, 205, 1))


class FileGateTests(unittest.TestCase):
    def setUp(self):
        owned = control.ROOT / '_work/ram-workflow-audit-20261029/pipeline'
        owned.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix='continuation-tests-', dir=owned)
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def test_failed_native_qualification_refuses_before_sources_or_bank_mutation(self):
        qualification = self.root / 'failed.json'
        control.save(qualification, dict(schema='cat-low-memory-native-qualification/1', core=control.CORE, passed=False), exclusive=True)
        argv = ['continue_bank.py', '--bank', str(self.root / 'bank'), '--run-root', str(self.root / 'run'),
                '--source-ref', '0' * 40, '--qualification', str(qualification), '--qualification-sha256', control.sha(qualification),
                '--min-physical-gib', '10', '--min-commit-gib', '12.5']
        with patch.object(sys, 'argv', argv), patch.object(control, 'source_pins') as sources:
            with self.assertRaises(AssertionError):
                control.main()
            sources.assert_not_called()
        self.assertFalse((self.root / 'bank').exists())
        self.assertFalse((self.root / 'run').exists())

    def test_changed_qualification_hash_refuses(self):
        path = self.root / 'q.json'
        control.save(path, {}, exclusive=True)
        with self.assertRaisesRegex(AssertionError, 'qualification changed'):
            control.qualified(path, '0' * 64)

    def test_progress_accounting_rejects_foreign_core_and_action(self):
        items = [dict(action='lance_walk', phases=128)]
        folder = self.root / 'lance_walk'; folder.mkdir()
        path = folder / 'progress.json'
        value = dict(producer_commit=control.CORE, action='lance_walk', phases_done=76)
        control.save(path, value)
        self.assertEqual(control.completed(self.root, items), 76)
        for change in [dict(producer_commit='wrong'), dict(action='mace_walk'), dict(phases_done=129)]:
            control.save(path, {**value, **change})
            with self.assertRaises(AssertionError):
                control.completed(self.root, items)

    def test_new_closed_state_and_unchanged_native_catalog_fields(self):
        items, proofs = [], {}
        for i in range(17):
            action = 'action_' + str(i)
            item = dict(action=action, phases=2, duration=.05); items.append(item)
            path = self.root / (action + '.json'); control.save(path, dict(action=action))
            proofs[action] = dict(receipt_pin=control.pin(path), files=[], receipt=dict(
                native_canvas=dict(width=384, height=384, pivot_px=[192, 144]), banks=[dict(key='part_'+str(j), bytes=12, sha256='a', index_bytes=8, index_sha256='b') for j in range(80)]))
        ledger = self.root / 'POLICY_LEDGER.json'; control.save(ledger, {})
        control.seal_closed(self.root, items, proofs, ledger, dict(path='qualification', sha256='q'))
        result = control.read(self.root / 'CLOSED.json')
        self.assertEqual(result['state'], 'CLOSED_NATIVE_LOW_MEMORY_BANK_NOT_INSTALLED')
        self.assertTrue(result['release_gate_integration_pending'])
        self.assertFalse(result['installed'])
        lines = (self.root / 'catalog.tsv').read_text().splitlines()
        self.assertEqual(lines[:3], ['CATV1', 'A\taction_0\t2\t0.05\t384\t384\t192\t240', 'B\taction_0\tpart_0\t12\ta\t8\tb'])
        self.assertEqual(sum(line.startswith('B\t') for line in lines), 1360)
        with self.assertRaisesRegex(AssertionError, 'Preserve prior'):
            control.seal_closed(self.root, items, proofs, ledger, {})

    def qualification_fixture(self):
        namespace = self.root / 'runtime/cataphract-low-memory-pilot-20261029'
        namespace.mkdir(parents=True)
        for name in ['capture.py', 'policy.py', 'qualify.py', 'reference.py']:
            (namespace / name).write_bytes((name + '\n').encode())
        work = self.root / '_work'; work.mkdir()
        evidence = work / 'evidence.json'; control.save(evidence, dict(passed=True))
        q = dict(schema='cat-low-memory-native-qualification/1', core=control.CORE, passed=True,
            captureSources={path.relative_to(self.root).as_posix(): control.sha(path) for path in [namespace / 'capture.py', namespace / 'policy.py']},
            comparison={**control.pin(evidence), 'passed': True}, comparisonInvocation=control.pin(evidence),
            manifests=[control.pin(evidence)], preservation=dict(passed=True, before=control.pin(evidence)),
            sourceGuards=dict(passed=True, evidence=[control.pin(evidence)]),
            memory=dict(passed=True, evidence=[control.pin(evidence)], admissionPhysicalGiB=10., admissionCommitGiB=12.5),
            timing=dict(phaseSeconds=[dict(seconds=80.)] * 3, simultaneousAB=False),
            qualificationSourceRef='0' * 40, qualificationSources=[control.pin(namespace / name) for name in ['qualify.py', 'reference.py']])
        path = work / 'qualification.json'; control.save(path, q)
        def git(command):
            return (self.root / command[-1].split(':', 1)[1]).read_bytes()
        return path, q, evidence, git

    def test_passed_exact_qualification_checks_evidence_and_capture_sources(self):
        path, q, evidence, git = self.qualification_fixture()
        with patch.object(control.subprocess, 'check_output', side_effect=git):
            self.assertEqual(control.qualified(path, control.sha(path), root=self.root), q)
            control.save(evidence, dict(passed=False))
            with self.assertRaisesRegex(AssertionError, 'evidence changed'):
                control.qualified(path, control.sha(path), root=self.root)

    def test_changed_capture_rejects_otherwise_passed_qualification(self):
        path, q, evidence, git = self.qualification_fixture()
        (self.root / next(iter(q['captureSources']))).write_text('changed\n')
        with self.assertRaisesRegex(AssertionError, 'capture changed'):
            control.qualified(path, control.sha(path), root=self.root)

    def test_nonfinite_admission_refuses(self):
        path, q, evidence, git = self.qualification_fixture()
        q['memory']['admissionPhysicalGiB'] = float('nan'); control.save(path, q)
        with patch.object(control.subprocess, 'check_output', side_effect=git):
            with self.assertRaises(AssertionError):
                control.qualified(path, control.sha(path), root=self.root)


if __name__ == '__main__':
    unittest.main()
