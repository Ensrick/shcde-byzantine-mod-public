"""Exercise the real queue's startup, failure cleanup and child exit boundary.

Only the third check launches a real, hidden, trivial Python child. It does not
launch Blender/the game. Mocked memory is a guard-control fixture, not evidence
that the machine has capacity for a native render.
"""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

O = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('r165_queue', O / 'run_bank.py')
queue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(queue)


class QueueChecks(unittest.TestCase):
    def test_status_keyword_has_no_parameter_collision(self):
        with tempfile.TemporaryDirectory(dir=O / '_work') as temp:
            with patch.object(queue, 'W', Path(temp)):
                state = {}
                queue.update(state, state='preflight', child_pid=None)
                saved = json.loads((Path(temp) / 'progress.json').read_bytes())
                self.assertEqual(saved['state'], 'preflight')
                self.assertIsNone(saved['child_pid'])

    def test_startup_failure_is_recorded_and_unlocks(self):
        with tempfile.TemporaryDirectory(dir=O / '_work') as temp:
            with patch.object(queue, 'W', Path(temp)), patch.object(queue, 'check_frozen', side_effect=RuntimeError('injected-freeze-refusal')):
                with patch('sys.argv', ['queue', '--blender', sys.executable]):
                    with self.assertRaisesRegex(RuntimeError, 'injected-freeze-refusal'):
                        queue.main()
                state = json.loads((Path(temp) / 'progress.json').read_bytes())
                self.assertEqual(state['state'], 'stopped-needs-review')
                self.assertIn('injected-freeze-refusal', state['error'])
                self.assertFalse((Path(temp) / 'worker.lock').exists())

    def test_nonzero_owned_child_refuses_next_stage(self):
        with tempfile.TemporaryDirectory(dir=O / '_work') as temp:
            folder = Path(temp)
            (folder / 'logs').mkdir()
            state = dict(processes=[])
            plan = dict(minimum_free_disk_bytes=0, launch_free_memory_bytes=4 * queue.GiB,
                        live_free_memory_reserve_bytes=2 * queue.GiB)
            with patch.object(queue, 'W', folder), patch.object(queue, 'check_frozen'), patch.object(queue, 'free_memory', return_value=8 * queue.GiB):
                with self.assertRaisesRegex(AssertionError, 'process failed'):
                    queue.launch([sys.executable, '-c', 'raise SystemExit(23)'], 'fixture-failed-child', state, plan)
            self.assertEqual(state['processes'][0]['exit_code'], 23)
            self.assertIsNone(state['child_pid'])
            self.assertEqual(len(state['processes']), 1)


if __name__ == '__main__':
    (O / '_work').mkdir(exist_ok=True)
    unittest.main(verbosity=2)
