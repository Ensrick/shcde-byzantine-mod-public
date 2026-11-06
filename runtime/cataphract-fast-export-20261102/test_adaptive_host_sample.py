"""Production supervisor logic with fake clocks, host/Job/process boundaries.

The 1.01-second census delay is injected, not an attribution of the real delay.
No actual processes, telemetry queries, pressure or native Jobs are started.
"""
import unittest
from unittest.mock import patch
import test_supervise_adaptive as fixtures


class DecisionSampleTests(unittest.TestCase):
    setUp = fixtures.AdaptiveSupervisorTests.setUp
    save_hold = fixtures.AdaptiveSupervisorTests.save_hold
    supervisor = fixtures.AdaptiveSupervisorTests.supervisor
    run_case = fixtures.AdaptiveSupervisorTests.run_case
    assert_retired = fixtures.AdaptiveSupervisorTests.assert_retired

    def delayed_census(self, operation=lambda: None):
        original = self.boundary.processes
        def delayed():
            value = original()
            if (self.root/'run/START').exists():
                self.boundary.now += 1.01
                operation()
            return value
        return patch.object(self.boundary, 'processes', delayed)

    def test_slow_conflict_census_renews_at_actual_decision(self):
        with self.delayed_census(): record = self.run_case()
        self.assertEqual(record['state'], 'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertIsNone(record['reason'])
        observation = record['adaptiveMemory']['lastObservation']
        self.assertLessEqual(abs(observation['owned_monotonic_seconds']-
                                 observation['observed_monotonic_seconds']), .011)
        self.assert_retired(record)

    def test_latest_critical_host_pressure_after_census_is_fatal(self):
        with self.delayed_census(lambda: setattr(self.boundary, 'runtime_available', 2*fixtures.GIB-1)):
            record = self.run_case()
        self.assertEqual(record['state'], 'STOPPED_BY_GUARD')
        self.assertEqual(record['reason'], 'adaptive-critical: critical-pressure-or-job-cap')
        self.assertEqual(record['adaptiveMemory']['lastObservation']['available_physical_bytes'],
                         2*fixtures.GIB-1)
        self.assertFalse((self.root/'run/MEMORY_PRESSURE.json').exists())
        self.assert_retired(record)

    def test_new_host_query_cannot_refresh_prior_owned_sample_age(self):
        snapshot = self.boundary.snapshot
        in_decision = [False]
        original = fixtures.subject.PilotSupervisor._adaptive_reason
        def decision(owner, *args, **kwargs):
            in_decision[0] = True
            try: return original(owner, *args, **kwargs)
            finally: in_decision[0] = False
        def delayed_fresh_host():
            if (self.root/'run/START').exists() and in_decision[0]:
                # Inject a scheduling delay before the new small host query.
                self.boundary.now += 1.01
            return snapshot()
        with patch.object(fixtures.subject.PilotSupervisor, '_adaptive_reason', decision), \
                patch.object(self.boundary, 'snapshot', delayed_fresh_host):
            record = self.run_case()
        self.assertEqual(record['state'], 'STOPPED_BY_GUARD')
        self.assertEqual(record['reason'], 'adaptive-critical: stale-or-slow-telemetry')
        observation = record['adaptiveMemory']['lastObservation']
        self.assertLess(observation['query_seconds'], .5)
        self.assertGreater(observation['observed_monotonic_seconds']-
                           observation['owned_monotonic_seconds'], 1.)
        self.assertFalse((self.root/'run/MEMORY_PRESSURE.json').exists())
        self.assert_retired(record)

    def refuse_renewed(self, mode):
        snapshot = self.boundary.snapshot
        in_decision = [False]
        original = fixtures.subject.PilotSupervisor._adaptive_reason
        def decision(owner, *args, **kwargs):
            in_decision[0] = True
            try: return original(owner, *args, **kwargs)
            finally: in_decision[0] = False
        def invalid():
            value = snapshot()
            if (self.root/'run/START').exists() and in_decision[0]:
                if mode == 'stale': value['monotonicSeconds'] -= 1.01
                elif mode == 'slow': value['querySeconds'] = .500001
                elif mode == 'future': value['monotonicSeconds'] += .01
                else: value['scopeProcessCount'] = 99
            return value
        with patch.object(fixtures.subject.PilotSupervisor, '_adaptive_reason', decision), \
                patch.object(self.boundary, 'snapshot', invalid):
            record = self.run_case()
        self.assertNotEqual(record['state'], 'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertNotEqual(record['state'], 'YIELDED_FOR_MEMORY')
        if mode == 'scope': self.assertEqual(record['reason'], 'host-scope-lost')
        else: self.assertIn('stale-or-slow-memory-telemetry', record['error'])
        self.assert_retired(record)

    def test_renewed_stale_sample_refuses(self): self.refuse_renewed('stale')
    def test_renewed_slow_sample_refuses(self): self.refuse_renewed('slow')
    def test_renewed_future_sample_refuses(self): self.refuse_renewed('future')
    def test_renewed_scope_loss_refuses(self): self.refuse_renewed('scope')


if __name__ == '__main__': unittest.main()
