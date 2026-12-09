"""Pure production-policy tests only; no Windows API, process, asset or fixture run.

Root executes these separately from the three actual tiny Job qualifications.
"""
import copy
import io
import importlib.util
from pathlib import Path
import unittest
from unittest import mock

PATH = Path(__file__).with_name('envelope.py')
SPEC = importlib.util.spec_from_file_location('r43_envelope_under_test', PATH)
e = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(e)


def good_sample():
    return {'schema': 'cat-native-memory-probe/1', 'availablePhysical': 9*e.GIB,
            'totalPhysical': 32*e.GIB, 'processAvailableCommit': 16*e.GIB,
            'processCommitLimit': 64*e.GIB, 'systemAvailableCommit': 16*e.GIB,
            'systemCommitTotal': 48*e.GIB, 'systemCommitLimit': 64*e.GIB,
            'scopeProcessCount': 455, 'performancePhysicalTotal': 32*e.GIB,
            'performanceAvailablePhysical': 9*e.GIB,
            'querySeconds': .01, 'monotonicSeconds': 100.}


class PolicyTests(unittest.TestCase):
    def test_only_dynamic_reads_retry_transient_missing_name(self):
        now = [0.]; calls = [0]
        def opening(path):
            calls[0] += 1
            if calls[0] == 1: raise FileNotFoundError(2, 'Controlled dynamic name gap')
            return io.BytesIO(b'{"nonce":"n","utc_ms":1000}')
        with (mock.patch.object(e, 'open_shared_read', side_effect=opening),
              mock.patch.object(e.time, 'perf_counter', side_effect=lambda: now[0]),
              mock.patch.object(e.time, 'sleep', side_effect=lambda seconds: now.__setitem__(0, now[0]+seconds))):
            row = e.read_handshake('controlled.json')
        self.assertEqual(calls[0], 2)
        self.assertEqual(row['utc_ms'], 1000)
        with self.assertRaises(ValueError): e.fresh_heartbeat(row, 'n', 6001)

    def test_static_missing_and_dynamic_acl_denial_do_not_retry(self):
        for dynamic, error in [(False, FileNotFoundError(2, 'Missing static input')),
                               (True, PermissionError(13, 'Unknown ACL denial'))]:
            with mock.patch.object(e, 'open_shared_read', side_effect=error) as opening:
                with self.assertRaises(OSError): e.read('controlled.json', dynamic=dynamic)
                self.assertEqual(opening.call_count, 1)

    def test_dynamic_missing_shares_one_absolute250ms_budget(self):
        now = [0.]
        with (mock.patch.object(e, 'open_shared_read', side_effect=FileNotFoundError(2, 'Persistent gap')) as opening,
              mock.patch.object(e.time, 'perf_counter', side_effect=lambda: now[0]),
              mock.patch.object(e.time, 'sleep', side_effect=lambda seconds: now.__setitem__(0, now[0]+seconds))):
            with self.assertRaises(FileNotFoundError): e.read_handshake('controlled.json')
        self.assertGreater(opening.call_count, 1)
        self.assertLessEqual(now[0], .25)

    def test_cpu_dispatch_requires_actual_capped_job(self):
        spec = importlib.util.spec_from_file_location('r43_cpu_job_guard_under_test', e.CPU_DISPATCH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)  # Definitions only; no __main__/Windows query.
        job = {'inAnyJob': True, 'immediateJobPresent': True, 'memoryLimitsKnown': True,
               'jobMemoryLimitEnabled': True, 'jobMemoryLimit': 3*e.GIB, 'limitFlags': 0x2200}
        module.validate_capped_job(job)
        for key, value in [('inAnyJob', False), ('memoryLimitsKnown', False),
                           ('jobMemoryLimitEnabled', False), ('jobMemoryLimit', 3*e.GIB-1),
                           ('limitFlags', 0x200), ('limitFlags', None)]:
            changed = dict(job); changed[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                module.validate_capped_job(changed)
        with self.assertRaises(ValueError):
            module.validate_capped_job({})

    def test_exact_real_boundary_is_only_snapshot_eligible(self):
        sample = good_sample(); census = {'count': 455, 'blenders': []}
        e.validate_sample(sample, census, 341, 100.1)
        self.assertTrue(e.eligible(sample, census))

    def test_every_real_reserve_and_foreign_blender_refuses(self):
        for key in ('availablePhysical', 'processAvailableCommit', 'systemAvailableCommit'):
            sample = good_sample(); sample[key] -= 1
            self.assertFalse(e.eligible(sample, {'blenders': []}))
        self.assertFalse(e.eligible(good_sample(), {'blenders': [{'pid': 1}]}))

    def test_unknown_stale_slow_filtered_incoherent_samples_refuse(self):
        cases = [('querySeconds', .501), ('monotonicSeconds', 98.9),
                 ('scopeProcessCount', 20), ('systemCommitTotal', 0),
                 ('processAvailableCommit', None), ('performanceAvailablePhysical', 0)]
        for key, value in cases:
            with self.subTest(key=key), self.assertRaises(ValueError):
                sample = good_sample(); sample[key] = value
                e.validate_sample(sample, {'count': 455, 'blenders': []}, 341, 100.1)
        with self.assertRaises(ValueError):
            e.validate_sample(good_sample(), {'count': 8, 'blenders': []}, 341, 100.1)
        with self.assertRaises(ValueError):
            e.validate_sample(good_sample(), {'count': 455, 'blenders': []}, 340, 100.1)

    def test_only_exact_command_roles_are_constructed(self):
        manifest = {'schema': 'lord_r43_cpu_cloth_9gib_launch/1',
                    'python_path': 'C:/bound/python.exe', 'freeze_path': 'D:/bound/FREEZE.json'}
        nonce = 'a'*32
        out = Path('C:/owned/run')
        normal = e.build_command(manifest, out, nonce, 'natural')
        self.assertEqual(normal['exe'], manifest['python_path'])
        self.assertEqual(normal['cwd'], str(e.REPO))
        self.assertEqual(normal['arguments'], ['-I', '-B', str(e.OWN/'tiny_fixture.py'),
            '--out', str(out/'fixture'), '--nonce', nonce, '--case', 'natural'])
        real = e.build_command(manifest, out, nonce)
        self.assertEqual(real['arguments'], ['-I', '-B', str(e.CPU_DISPATCH), '--freeze',
            manifest['freeze_path'], '--stage', 'solve', '--resource-grant', 'R43_ENVELOPE_'+nonce])
        with self.assertRaises(ValueError):
            e.build_command(manifest, out, nonce, 'blender')
        with self.assertRaises(ValueError):
            e.build_command(manifest, out, 'forged nonce', 'natural')

    def test_exact_saved_audit_command_is_separate_from_solve(self):
        manifest = {'schema': e.AUDIT_SCHEMA, 'python_path': 'C:/bound/python.exe',
                    'solve_freeze_path': 'D:/bound/dispatch_solve/SOLVE_FREEZE.json',
                    'audit_out': 'D:/bound/saved_audit_cpu9'}
        command = e.build_command(manifest, Path('C:/owned/run'), 'a'*32)
        self.assertEqual(command['arguments'], ['-I', '-B', str(e.CPU_AUDIT), '--solve-freeze',
            manifest['solve_freeze_path'], '--out', manifest['audit_out'], '--resource-grant', 'R43_AUDIT9_'+'a'*32])
        self.assertNotIn('--stage', command['arguments'])

    def test_audit_manifest_binds_candidate_freeze_and_owned_output(self):
        case = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r2')
        value = {'schema': e.AUDIT_SCHEMA, 'python_path': 'C:/bound/python.exe',
                 'pwsh_path': 'C:/bound/pwsh.exe', 'output_root': 'C:/owned',
                 'scope_process_minimum': 341, 'freeze_path': str(case/'FREEZE.json'),
                 'freeze_sha256': e.FREEZE_SHA, 'solve_freeze_path': str(case/'dispatch_solve/SOLVE_FREEZE.json'),
                 'solve_freeze_sha256': 'b'*64, 'candidate_path': 'D:/bound/candidate.blend',
                 'candidate_sha256': 'c'*64, 'audit_out': str(case/'saved_audit_cpu9'),
                 'stage': 'CPU saved audit only', 'rendering_authorized_by_this_packet': False}
        files = {str(p): h for p, h in [(e.HIDDEN,e.HIDDEN_SHA),(e.PROBE,e.PROBE_SHA),
            (e.LEGACY,e.LEGACY_SHA),(e.CPU_DISPATCH,e.CPU_DISPATCH_SHA),(e.CPU_AUDIT,e.CPU_AUDIT_SHA),
            (e.PARENT_AUDIT,e.PARENT_AUDIT_SHA),(case/'FREEZE.json',e.FREEZE_SHA),
            (e.R43.parent/'cloth_pipeline/saved_audit_v8/run_saved_audit_v8.py','c24c0b37380eb9330af551f4e922f8668bc3726c57b3b554d575938b3d4ccf74'),
            (case/'dispatch_solve/SOLVE_FREEZE.json','b'*64),(Path(value['candidate_path']),'c'*64)]}
        files.update({str(e.OWN/n): 'a'*64 for n in e.OWN_CODE})
        files.update({str(Path(value['python_path'])):'d'*64,str(Path(value['pwsh_path'])):'e'*64})
        value['input_files'] = files
        # Filesystem bytes are separately enforced in production. These cases
        # isolate the actual manifest's role/path/membership receiver only.
        with (mock.patch.object(e,'absolute',side_effect=lambda x: Path(x)),
              mock.patch.object(e,'digest',return_value='a'*64),
              mock.patch.object(e,'verify_files'), mock.patch.object(e.os.path,'samefile',return_value=True)):
            e.validate_manifest(value)
            for key, changed in [('solve_freeze_path',str(case/'wrong.json')),
                                 ('audit_out','D:/outside_case'),('candidate_sha256','not-a-sha'),
                                 ('stage','CPU render'),('rendering_authorized_by_this_packet',True)]:
                bad = dict(value); bad[key] = changed
                with self.subTest(key=key), self.assertRaises(ValueError): e.validate_manifest(bad)
            bad = copy.deepcopy(value); del bad['input_files'][str(Path(value['candidate_path']))]
            with self.assertRaises(ValueError): e.validate_manifest(bad)
            bad = copy.deepcopy(value)
            del bad['input_files'][str(e.R43.parent/'cloth_pipeline/saved_audit_v8/run_saved_audit_v8.py')]
            with self.assertRaisesRegex(ValueError, 'Required source/input pin missing'):
                e.validate_manifest(bad)

    def test_fixture_floor_does_not_pass_real_admission(self):
        sample = good_sample()
        sample['availablePhysical'] = 4*e.GIB
        sample['processAvailableCommit'] = sample['systemAvailableCommit'] = 6*e.GIB
        self.assertTrue(e.eligible(sample, {'blenders': []}, fixture=True))
        self.assertFalse(e.eligible(sample, {'blenders': []}))

    def test_only_tiny_fixture_may_coexist_with_another_blender(self):
        census = {'count': 465, 'blenders': [{'pid': 5356, 'exe': 'blender.exe'}]}
        sample = good_sample()
        self.assertTrue(e.eligible(sample, census, fixture=True))
        self.assertFalse(e.eligible(sample, census))
        sample['availablePhysical'] = 4*e.GIB-1
        self.assertFalse(e.eligible(sample, census, fixture=True))

    def test_heartbeat_identity_age_and_unknowns_refuse(self):
        e.fresh_heartbeat({'nonce': 'n', 'utc_ms': 1000}, 'n', 6000)
        for row, now in [({'nonce': 'other', 'utc_ms': 1000}, 1001),
                         ({'nonce': 'n', 'utc_ms': 1000}, 6001),
                         ({'nonce': 'n', 'utc_ms': None}, 1001),
                         ({'nonce': 'n', 'utc_ms': 3000}, 1000)]:
            with self.assertRaises(ValueError):
                e.fresh_heartbeat(row, 'n', now)

    def test_json_duplicate_key_refuses(self):
        with self.assertRaises(ValueError):
            e.unique_object([('nonce', 'one'), ('nonce', 'two')])

    def test_sources_keep_exact_role_and_protected_gate(self):
        text = PATH.read_text('utf-8')
        self.assertIn("default=90.", text)
        self.assertIn('now-stable >= 60.', text)
        self.assertIn('9*GIB, 16*GIB', text)
        self.assertIn("'job_bytes': 128*1024**2 if fixture else 3*GIB", text)
        self.assertNotIn('os.kill(', text)
        self.assertNotIn('taskkill', text)
        ps = PATH.with_name('run_host.ps1').read_text('utf-8')
        for forbidden in ('.WindowsOnUserDesktop(', '.WindowsOnPrivateDesktop(',
                          '.VisibleDialogsOfRun(', '.DialogText('):
            self.assertNotIn(forbidden, ps)


if __name__ == '__main__':
    unittest.main()
