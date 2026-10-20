"""Exercise the real queue's startup, failure cleanup and child exit boundary.

Only the third check launches a real, hidden, trivial Python child. It does not
launch Blender/the game. Mocked memory is a guard-control fixture, not evidence
that the machine has capacity for a native render.
"""
import importlib.util
import json
import subprocess
import os
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import capacity_resume as resume

O = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('r165_queue', O / 'run_bank.py')
queue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(queue)


class QueueChecks(unittest.TestCase):
    def test_production_storage_guard_and_native_bootstrap_arguments(self):
        with tempfile.TemporaryDirectory(dir=O / '_work') as temp:
            folder=Path(temp);(folder/'logs').mkdir()
            state=dict(processes=[])
            plan=dict(minimum_free_disk_bytes=0, launch_free_memory_bytes=12*queue.GiB,live_free_memory_reserve_bytes=2*queue.GiB,
                      storage_preflight_script='.storage-maintenance/Invoke-AIStorageMaintenance.ps1',storage_output_directory=str(folder),storage_peak_gib=40,
                      temporary_directory=str(folder/'native_temp'),native_factory_startup=True,native_python_bootstrap='art/border_rider/production/r168/bootstrap.py')
            from unittest.mock import MagicMock
            child=MagicMock();child.__enter__.return_value=child;child.pid=12345;child.returncode=0;child.poll.return_value=0
            with patch.object(queue,'W',folder),patch.object(queue,'check_frozen'),patch.object(queue,'free_memory',return_value=16*queue.GiB),patch.object(queue.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='guard-ok',stderr='')) as guard,patch.object(queue.subprocess,'Popen',return_value=child) as start:
                queue.launch(['blender.exe','-b','--python','render.py','--','moving_aim_1'],'fixture-bootstrap',state,plan,True)
            args=guard.call_args.args[0];self.assertIn('FreeSpace',args);self.assertIn('40',args);self.assertIn(str(folder),args)
            cmd=start.call_args.args[0];self.assertEqual(cmd[1],'--factory-startup');self.assertLess(cmd.index(str(queue.R/'art/border_rider/production/r168/bootstrap.py')),cmd.index('render.py'))
            self.assertEqual(start.call_args.kwargs['env']['TEMP'],str(folder/'native_temp'))
            self.assertEqual(start.call_args.kwargs['env']['PATH'],os.environ['PATH'])
            self.assertEqual(start.call_args.kwargs['env']['DOTNET_ADD_GLOBAL_TOOLS_TO_PATH'],'false')
            self.assertEqual(start.call_args.kwargs['env']['DOTNET_GENERATE_ASPNET_CERTIFICATE'],'false')

    def test_exited_child_retaining_windows_handle_is_not_live(self):
        # Keep Popen's Windows handle alive after wait(). OpenProcess can still
        # succeed here; the process object must be tested for termination.
        child = subprocess.Popen([sys.executable, '-c', 'raise SystemExit(0)'], creationflags=0x08000000)
        try:
            self.assertEqual(child.wait(timeout=15), 0)
            self.assertFalse(resume.pid_live(child.pid), 'Exited child retains a process object, not a running worker')
            self.assertTrue(resume.pid_live(os.getpid()), 'Actual current process remains protected')
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=15)

    def test_only_memory_guard_failure_may_resume(self):
        with self.assertRaisesRegex(AssertionError, 'Only a proven'):
            resume.archive_capacity_stop(dict(state='stopped-needs-review', error='missing frame'))

    def test_live_worker_outputs_are_protected(self):
        with patch.object(resume, 'pid_live', return_value=True):
            with self.assertRaisesRegex(AssertionError, 'still alive'):
                resume.archive_capacity_stop(dict(state='stopped-needs-review', error='CAPACITY STOP:', worker_pid=999))

    def test_capacity_archive_preserves_partial_and_other_actions(self):
        with tempfile.TemporaryDirectory(dir=O / '_work') as temp:
            root = Path(temp).resolve()
            revision, source = root / 'r165', root / 'r164'
            work = revision / '_work'
            (work / 'logs').mkdir(parents=True)
            (revision / 'plan.json').write_text(json.dumps(dict(actions=[dict(id='moving_aim_1')])))
            raw = source / '_work/raw/moving_aim_1'
            raw.mkdir(parents=True)
            (raw / 'unfinished.bin').write_bytes(b'original-partial')
            protected = source / '_work/raw/moving_aim_0/frames.json'
            protected.parent.mkdir()
            protected.write_bytes(b'protected-completed-action')
            log = work / 'logs/moving_aim_1_raw.txt'
            log.write_text('capacity fixture')
            state = dict(state='stopped-needs-review', error='CAPACITY STOP:', worker_pid=999,
                         child_pid=None, stage='moving_aim_1/raw', log=log.relative_to(root).as_posix())
            with patch.multiple(resume, O=revision, S=source, W=work, R=root), patch.object(resume, 'pid_live', return_value=False):
                receipt = resume.archive_capacity_stop(state)
            archived = root / receipt['archive']
            self.assertEqual((archived / 'partial/unfinished.bin').read_bytes(), b'original-partial')
            self.assertEqual(protected.read_bytes(), b'protected-completed-action')
            self.assertFalse(raw.exists())
            self.assertEqual(receipt['files']['unfinished.bin'], queue.sha(archived / 'partial/unfinished.bin'))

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
