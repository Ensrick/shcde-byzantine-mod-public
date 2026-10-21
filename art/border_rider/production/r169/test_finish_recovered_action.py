"""Finite dispatcher guards with fake child work and real receipt validators.

No real finish/pack/Blender process is launched. The shared R165 child launcher's
existing tests own resource/process behavior. These tests cover the new bounded
dispatch, result gates, preservation, separate state and failure cleanup.
"""
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import finish_recovered_action as downstream
import recover_stale_pilot as recovery
from test_recovery import Fixture, original, save

QUEUE_SPEC = importlib.util.spec_from_file_location('r169_test_original_queue',
    Path(__file__).resolve().parent.parent / 'r165/run_bank.py')
original_queue = importlib.util.module_from_spec(QUEUE_SPEC)
QUEUE_SPEC.loader.exec_module(original_queue)


class DownstreamChecks(unittest.TestCase):
    def setUp(self):
        work = Path(__file__).resolve().parent / '_work/downstream-tests'
        work.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=work)
        root = Path(self.temp.name).resolve()
        self.assertTrue(root.is_relative_to(work.resolve()))
        self.addCleanup(self.temp.cleanup)
        self.f = f = Fixture(root)
        source = root / 'art/border_rider/production/r164'
        for name in ('render.py', 'finish.py', 'pack.py', 'inputs.json'):
            (source / name).write_bytes(b'synthetic frozen source: ' + name.encode())
        plan_path = root / 'art/border_rider/production/r165/plan.json'
        save(plan_path, dict(actions=[dict(id=downstream.ACTION, samples=64, facings=list(range(8)), candidate_sha256='1' * 64)],
                            auxiliary_launch_free_memory_bytes=3 * recovery.GiB, live_free_memory_reserve_bytes=2 * recovery.GiB))
        raw = json.loads((f.raw / 'frames.json').read_bytes())
        raw.update(exporter_sha256=recovery.sha(source / 'render.py'), inputs_sha256=recovery.sha(source / 'inputs.json'),
                   camera=dict(canvas=[384, 384]))
        save(f.raw / 'frames.json', raw)
        f.known['rawReceiptSha256'] = recovery.sha(f.raw / 'frames.json')
        f.known['controls'][str(plan_path.relative_to(root)).replace('\\', '/')] = recovery.sha(plan_path)
        f.apply()
        self.calls = []
        self.q = q = SimpleNamespace(R=root, S=source, W=root / 'art/border_rider/production/r165/_work', ex=original, sha=recovery.sha)
        def update(record, **values):
            previous = original_queue.W
            try:
                original_queue.W = q.W
                original_queue.update(record, **values)
            finally:
                original_queue.W = previous
        q.update = update
        q.launch = self.fake_launch
        self.tool = downstream.RecoveredAction(root, q, guard=f.tool,
            preservation_sha256=recovery.sha(root / recovery.ARCHIVE / 'result.json'))

    def fake_launch(self, command, label, state, plan, native=False):
        self.calls.append(dict(command=command, label=label, plan=plan, native=native))
        source, action = self.q.S, downstream.ACTION
        if Path(command[1]).name == 'finish.py':
            raw_path = self.f.raw / 'frames.json'
            data = json.loads(raw_path.read_bytes())
            data.update(raw_receipt_sha256=recovery.sha(raw_path), finish_sha256=recovery.sha(source / 'finish.py'))
            save(source / '_work/finished' / action / 'frames.json', data)
        elif Path(command[1]).name == 'pack.py':
            finished = source / '_work/finished' / action / 'frames.json'
            for layer in ('lower', 'upper'):
                folder = source / '_work/atlas' / action / layer
                folder.mkdir(parents=True)
                for name in ('page0.png', 'page0_m.png', 'frames.tsv'):
                    (folder / name).write_bytes(b'explicit synthetic child boundary')
                save(folder / 'manifest.json', dict(layer=layer, frame_count=512, frames=[{}] * 512,
                    input_frames_sha256=recovery.sha(finished), frames_tsv_sha256=recovery.sha(folder / 'frames.tsv'),
                    pages=[dict(file='page0.png', mask='page0_m.png', sha256=recovery.sha(folder / 'page0.png'), mask_sha256=recovery.sha(folder / 'page0_m.png'))]))
        else:
            self.fail('Unexpected child path')

    def run_candidate(self):
        plan = self.tool.plan()
        return self.tool.run(plan, recovery.hashlib.sha256(recovery.canonical(plan)).hexdigest())

    def test_plan_does_not_launch_or_create_operation_output(self):
        plan = self.tool.plan()
        self.assertEqual([Path(row[0]).name for row in plan['commands']], ['finish.py', 'pack.py'])
        self.assertEqual(plan['nativeRenderChildren'], 0)
        self.assertEqual(self.calls, [])
        self.assertFalse((self.f.root / downstream.WORK).exists())

    def test_only_two_nonrender_children_and_separate_state(self):
        original_state = (self.f.root / next(iter(self.f.known['evidence']))).read_bytes()
        result = self.run_candidate()
        self.assertEqual([Path(row['command'][1]).name for row in self.calls], ['finish.py', 'pack.py'])
        self.assertTrue(all(not row['native'] for row in self.calls))
        self.assertTrue(all(row['plan']['storage_peak_gib'] == 4 for row in self.calls))
        self.assertTrue(all(row['plan']['auxiliary_launch_free_memory_bytes'] == 3 * recovery.GiB for row in self.calls))
        self.assertEqual(result['state'], 'finishpack-complete-semantic-pending')
        self.assertFalse(result['full_action_complete'])
        self.assertTrue(result['semantic_pending'])
        self.assertEqual((self.f.root / next(iter(self.f.known['evidence']))).read_bytes(), original_state)
        self.assertEqual(self.f.tool.inventory(self.f.root / recovery.ARCHIVE / 'finished'), self.f.known['pilotFiles'])
        self.assertFalse((self.f.root / recovery.LOCK).exists())
        self.assertFalse((self.q.S / '_work/semantic' / downstream.ACTION).exists())

    def test_changed_preservation_result_refuses_before_children(self):
        (self.f.root / recovery.ARCHIVE / 'result.json').write_text('{}')
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'preservation result changed'):
            self.tool.plan()
        self.assertEqual(self.calls, [])

    def test_existing_producer_lock_is_respected(self):
        (self.f.root / recovery.LOCK).write_bytes(b'foreign-worker')
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'producer lock'):
            self.tool.plan()
        self.assertEqual(self.calls, [])

    def test_child_failure_stops_second_step_and_preserves_own_evidence(self):
        def fail(*args, **kwargs):
            self.calls.append('failed-child')
            raise RuntimeError('controlled child failure')
        self.q.launch = fail
        with self.assertRaisesRegex(RuntimeError, 'controlled child failure'):
            self.run_candidate()
        self.assertEqual(self.calls, ['failed-child'])
        state = json.loads((self.f.root / downstream.WORK / 'progress.json').read_bytes())
        self.assertEqual(state['state'], 'stopped-needs-review')
        self.assertFalse((self.f.root / recovery.LOCK).exists())
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'Prior operation evidence'):
            self.tool.plan()

    def test_wrong_plan_hash_never_acquires_lock_or_launches(self):
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'plan hash differs'):
            self.tool.run(self.tool.plan(), '0' * 64)
        self.assertEqual(self.calls, [])
        self.assertFalse((self.f.root / recovery.LOCK).exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
