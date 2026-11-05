"""Deterministic pressure trajectories; no OS queries, allocations or sleeping."""
from dataclasses import replace
import unittest

from adaptive_memory import (AdaptiveMemoryPolicy, AdaptiveMemorySettings, BoundedMemoryRequest,
    CURRENT_PRIVATE_ACCOUNTING, GIB, MAX_JOB_BYTES, MemoryMode, MemoryObservation)


class FakeClock:
    def __init__(self): self.now = 10.
    def advance(self, seconds=.25): self.now += seconds; return self.now


def observation(clock, *, free=7*GIB, commit=12*GIB, process_commit=None,
                owned=0, job=0, job_limit=MAX_JOB_BYTES):
    return MemoryObservation(32*GIB, free, 64*GIB, commit if process_commit is None else process_commit,
        64*GIB, commit, 64*GIB-commit, clock.now-.05, .01, owned, job, clock.now-.02, job_limit)


class AdaptiveMemoryTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.policy = AdaptiveMemoryPolicy()
        self.request = BoundedMemoryRequest(GIB//2, GIB//2)

    def decide(self, *, policy=None, request=None, advance=.25, quiesced=False, **values):
        self.clock.advance(advance)
        return (policy or self.policy).decide(observation(self.clock, **values), request or self.request,
            self.clock.now, quiesced=quiesced)

    def test_incremental_bootstrap_runs_below_previous_whole_job_gate(self):
        decision = self.decide(free=7*GIB)
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.physical_growth_bytes, GIB//2)
        self.assertEqual(decision.projected_available_physical_bytes, 13*GIB//2)

    def test_bootstrap_burst_margin_exact_boundary(self):
        for delta, expected in ((-1, MemoryMode.WAIT), (0, MemoryMode.RUN), (1, MemoryMode.RUN)):
            p = AdaptiveMemoryPolicy()
            decision = self.decide(policy=p, free=19*GIB//4+delta)
            self.assertEqual(decision.mode, expected)

    def test_ordinary_70_to_80_percent_desktop_trajectory_keeps_running(self):
        request = BoundedMemoryRequest(11*GIB//4, GIB//4)
        for free in (int(9.6*GIB), 9*GIB, 8*GIB, 7*GIB, int(6.4*GIB)):
            decision = self.decide(request=request, free=free, owned=5*GIB//2, job=3*GIB)
            self.assertEqual(decision.mode, MemoryMode.RUN)
            self.assertEqual(decision.physical_growth_bytes, GIB//4)

    def test_physical_pause_requires_acknowledgement_and_release_recommendation(self):
        self.decide()
        decision = self.decide(free=int(3.9*GIB), owned=5*GIB//2, job=3*GIB)
        self.assertEqual(decision.mode, MemoryMode.QUIESCE)
        self.assertTrue(decision.checkpoint_release)
        self.assertTrue(decision.restart_required)
        decision = self.decide(free=10*GIB, owned=5*GIB//2, job=3*GIB)
        self.assertEqual(decision.mode, MemoryMode.QUIESCE)
        self.assertEqual(decision.reason, "awaiting-quiescence-acknowledgement")

    def test_release_then_6_8_free_and_2_5_reload_resumes_without_8_gib_gate(self):
        self.decide()
        self.decide(free=int(3.9*GIB), owned=5*GIB//2, job=3*GIB)
        reload = BoundedMemoryRequest(5*GIB//2, GIB//2)
        first = self.decide(request=reload, free=int(6.8*GIB), commit=10*GIB,
            owned=0, job=3*GIB, quiesced=True)
        self.assertEqual(first.mode, MemoryMode.WAIT)
        self.assertGreaterEqual(first.projected_available_physical_bytes, 17*GIB//4)
        for _ in range(3):
            self.assertEqual(self.decide(request=reload, free=int(6.8*GIB), job=3*GIB, advance=.5).mode, MemoryMode.WAIT)
        self.assertEqual(self.decide(request=reload, free=int(6.8*GIB), job=3*GIB, advance=.5).mode, MemoryMode.RUN)

    def test_recovery_requires_global_resume_and_projected_growth_margin(self):
        request = BoundedMemoryRequest(5*GIB//2, GIB//2)
        self.assertEqual(self.decide(free=int(3.9*GIB)).mode, MemoryMode.WAIT)
        for free in (int(5.4*GIB), int(6.4*GIB), int(6.7*GIB)):
            self.assertEqual(self.decide(request=request, free=free).reason, "waiting-for-growth-headroom")

    def test_pressure_flap_resets_recovery_dwell(self):
        self.decide(free=4*GIB)
        self.assertEqual(self.decide(free=6*GIB).reason, "recovery-dwell")
        self.decide(free=int(5.4*GIB), advance=.75)
        decision = self.decide(free=6*GIB)
        self.assertEqual(decision.recovery_remaining_seconds, 2.)

    def test_unobserved_time_cannot_satisfy_recovery_dwell(self):
        self.decide(free=4*GIB)
        self.decide(free=6*GIB)
        decision = self.decide(free=6*GIB, advance=3.)
        self.assertEqual(decision.mode, MemoryMode.WAIT)
        self.assertEqual(decision.recovery_remaining_seconds, 2.)

    def test_commit_pressure_is_independent_and_receives_no_working_set_credit(self):
        self.decide()
        decision = self.decide(free=7*GIB, process_commit=int(4.3*GIB),
            owned=5*GIB//2, job=3*GIB, request=BoundedMemoryRequest(11*GIB//4, GIB//4))
        self.assertEqual(decision.mode, MemoryMode.QUIESCE)
        self.assertEqual(decision.projected_available_commit_bytes, int(4.3*GIB)-GIB//4)
        self.assertEqual(decision.projected_job_commit_bytes, 13*GIB//4)

    def test_system_commit_pressure_also_blocks_bootstrap(self):
        self.assertEqual(self.decide(commit=4*GIB).mode, MemoryMode.WAIT)

    def test_tiny_actual_job_limit_is_allowed_and_never_raised(self):
        tiny = BoundedMemoryRequest(64*2**20, 64*2**20)
        self.assertTrue(self.decide(request=tiny, job_limit=128*2**20).allowed)
        decision = self.decide(request=tiny, job=96*2**20, owned=64*2**20, job_limit=128*2**20)
        self.assertEqual(decision.mode, MemoryMode.QUIESCE)
        self.assertEqual(decision.projected_job_commit_bytes, 160*2**20)
        self.assertTrue(decision.restart_required)

    def test_falling_current_private_is_valid_with_unchanged_high_historical_peak_audit(self):
        request = BoundedMemoryRequest(64*2**20, 64*2**20)
        historical_peak = MAX_JOB_BYTES+348160
        # The supervisor retains the historical peak outside the policy input.
        # Current PrivateUsage is allowed to fall after allocations are freed.
        for current in (3*GIB, 2*GIB, 0):
            audit = dict(current_private_bytes=current, historical_job_peak_bytes=historical_peak)
            decision = self.decide(request=request, owned=0, job=audit['current_private_bytes'])
            self.assertTrue(decision.allowed)
            self.assertEqual(decision.projected_job_commit_bytes,current+request.commit_growth_bytes)
            self.assertEqual(audit['historical_job_peak_bytes'],MAX_JOB_BYTES+348160)

    def test_current_private_and_full_growth_job_boundary_are_still_enforced(self):
        growth = 64*2**20
        request = BoundedMemoryRequest(0,growth)
        for delta,mode in ((0,MemoryMode.RUN),(1,MemoryMode.WAIT)):
            decision = self.decide(policy=AdaptiveMemoryPolicy(),request=request,
                job=MAX_JOB_BYTES-growth+delta)
            self.assertEqual(decision.mode,mode)
            self.assertEqual(decision.projected_job_commit_bytes,MAX_JOB_BYTES+delta)
        self.assertEqual(self.decide(policy=AdaptiveMemoryPolicy(),request=BoundedMemoryRequest(0,0),
            job=MAX_JOB_BYTES+1).reason,'critical-pressure-or-job-cap')

    def test_current_private_and_WS_never_reduce_required_commit_growth(self):
        request = BoundedMemoryRequest(11*GIB//4,GIB//2)
        for current in (3*GIB,2*GIB):
            decision=self.decide(request=request,owned=5*GIB//2,job=current)
            self.assertTrue(decision.allowed)
            self.assertEqual(decision.projected_job_commit_bytes,current+GIB//2)
            self.assertEqual(decision.projected_available_commit_bytes,12*GIB-GIB//2)

    def test_job_limit_cannot_change_within_policy_lifetime(self):
        request = BoundedMemoryRequest(64*2**20, 64*2**20)
        self.decide(request=request, job_limit=128*2**20)
        self.assertEqual(self.decide(request=request).reason, "job-limit-changed")

    def test_external_quiescence_reuses_recovery_and_never_clears_fatal(self):
        self.decide()
        self.policy.request_quiescence()
        self.assertEqual(self.decide(quiesced=True, free=6*GIB).reason, "recovery-dwell")
        self.assertTrue(self.decide(free=2*GIB-1).fatal)
        self.policy.request_quiescence()
        self.assertTrue(self.decide().fatal)

    def test_critical_physical_commit_and_job_violations_latch_fatal(self):
        for values in (dict(free=2*GIB-1), dict(commit=2*GIB-1),
                       dict(process_commit=2*GIB-1), dict(job=MAX_JOB_BYTES+1)):
            p = AdaptiveMemoryPolicy()
            self.assertTrue(self.decide(policy=p, **values).fatal)
            self.assertTrue(self.decide(policy=p).fatal)

    def test_stop_watchdog_and_nonliteral_controls_are_fatal(self):
        for values in (dict(stop_requested=True), dict(watchdog_ok=False), dict(quiesced=1)):
            p = AdaptiveMemoryPolicy()
            self.assertTrue(p.decide(observation(self.clock), self.request, self.clock.now, **values).fatal)

    def test_stale_slow_future_and_reused_observations_are_fatal(self):
        sample = observation(self.clock)
        for changed in (replace(sample, observed_monotonic_seconds=self.clock.now-2),
                replace(sample, owned_monotonic_seconds=self.clock.now-2), replace(sample, query_seconds=.6),
                replace(sample, observed_monotonic_seconds=self.clock.now+1),
                replace(sample, owned_monotonic_seconds=self.clock.now+1)):
            self.assertTrue(AdaptiveMemoryPolicy().decide(changed, self.request, self.clock.now).fatal)
        self.assertTrue(self.policy.decide(sample, self.request, self.clock.now).allowed)
        self.assertTrue(self.policy.decide(sample, self.request, self.clock.now+.1).fatal)

    def test_clock_regression_is_fatal_even_with_fresh_counters(self):
        self.decide()
        self.clock.now -= .1
        self.assertEqual(self.policy.decide(observation(self.clock), self.request, self.clock.now).reason, "clock-regressed")

    def test_settings_requests_and_counter_coherence_fail_closed(self):
        for changed in (dict(physical_pause_bytes=2*GIB), dict(commit_resume_bytes=3*GIB),
                dict(burst_margin_bytes=0), dict(max_sample_age_seconds=2), dict(max_query_seconds=.6),
                dict(recovery_dwell_seconds=float("nan")), dict(physical_critical_bytes=True)):
            with self.assertRaises(ValueError): AdaptiveMemorySettings(**changed)
        for values in ((-1, 0), (True, 0), (0, MAX_JOB_BYTES+1)):
            with self.assertRaises(ValueError): BoundedMemoryRequest(*values)
        sample = observation(self.clock)
        for changed in (dict(job_limit_bytes=MAX_JOB_BYTES+1), dict(job_limit_bytes=0),
                dict(scope_process_count=1), dict(system_available_commit_bytes=1),
                dict(available_physical_bytes=33*GIB), dict(own_working_set_bytes=True),
                dict(commit_accounting="current-unqualified"),dict(commit_accounting="whole-job-peak-conservative"),
                dict(commit_accounting=None),dict(commit_accounting=True)):
            with self.assertRaises(ValueError): replace(sample, **changed)

    def test_native_sample_adapter_detaches_and_preserves_counter_meaning(self):
        raw = dict(schema="cat-native-memory-probe/1", totalPhysical=32*GIB, availablePhysical=7*GIB,
            processCommitLimit=64*GIB, processAvailableCommit=12*GIB, systemCommitLimit=64*GIB,
            systemAvailableCommit=12*GIB, systemCommitTotal=52*GIB, monotonicSeconds=9.95,
            querySeconds=.01, scopeProcessCount=400,historicalJobPeakBytes=MAX_JOB_BYTES+348160)
        sample = MemoryObservation.from_probe(raw, own_working_set_bytes=0, observed_job_commit_bytes=2*GIB,
            owned_monotonic_seconds=9.98, job_limit_bytes=128*2**20,
            commit_accounting=CURRENT_PRIVATE_ACCOUNTING)
        raw["availablePhysical"] = 0
        self.assertEqual(sample.available_physical_bytes, 7*GIB)
        self.assertEqual(sample.job_limit_bytes, 128*2**20)
        self.assertEqual(sample.observed_job_commit_bytes,2*GIB)
        self.assertEqual(sample.commit_accounting,'job-member-current-private-sum')
        self.assertNotIn('historicalJobPeakBytes',sample.__dict__)


if __name__ == "__main__": unittest.main()
