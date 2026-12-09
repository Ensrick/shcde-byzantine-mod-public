"""Pure production-policy tests only; no Windows API, process, asset or fixture run.

Root executes these separately from the three actual tiny Job qualifications.
"""
import copy
import importlib.util
from pathlib import Path
import unittest

PATH = Path(__file__).with_name('envelope.py')
SPEC = importlib.util.spec_from_file_location('r43_envelope_under_test', PATH)
e = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(e)


def good_sample():
    return {'schema': 'cat-native-memory-probe/1', 'availablePhysical': 16*e.GIB,
            'totalPhysical': 32*e.GIB, 'processAvailableCommit': 16*e.GIB,
            'processCommitLimit': 64*e.GIB, 'systemAvailableCommit': 16*e.GIB,
            'systemCommitTotal': 48*e.GIB, 'systemCommitLimit': 64*e.GIB,
            'scopeProcessCount': 455, 'performancePhysicalTotal': 32*e.GIB,
            'performanceAvailablePhysical': 16*e.GIB,
            'querySeconds': .01, 'monotonicSeconds': 100.}


class PolicyTests(unittest.TestCase):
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

    def test_fixture_floor_does_not_pass_real_admission(self):
        sample = good_sample()
        sample['availablePhysical'] = 4*e.GIB
        sample['processAvailableCommit'] = sample['systemAvailableCommit'] = 6*e.GIB
        self.assertTrue(e.eligible(sample, {'blenders': []}, fixture=True))
        self.assertFalse(e.eligible(sample, {'blenders': []}))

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
        self.assertIn('16*GIB, 16*GIB', text)
        self.assertIn("'job_bytes': 128*1024**2 if fixture else 3*GIB", text)
        self.assertNotIn('os.kill(', text)
        self.assertNotIn('taskkill', text)
        ps = PATH.with_name('run_host.ps1').read_text('utf-8')
        for forbidden in ('.WindowsOnUserDesktop(', '.WindowsOnPrivateDesktop(',
                          '.VisibleDialogsOfRun(', '.DialogText('):
            self.assertNotIn(forbidden, ps)


if __name__ == '__main__':
    unittest.main()
