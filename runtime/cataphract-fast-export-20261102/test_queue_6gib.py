"""Actual Wqueue/policy/authority, explicit OS child/host/proof fakes only."""
from dataclasses import replace
import unittest
from unittest.mock import patch

import adaptive_export_queue as subject
import test_adaptive_export_queue as base

GIB=2**30
EXPECTED_JOB=6*GIB


class SixGiBQueueTests(unittest.TestCase):
    def test_configured_export_budget_and_reload_charge_are_literal_six_gib(self):
        first=base.completed(1)
        first.update(maximumObservedParent_peak_ws=int(3.19*GIB),
                     finalJob=dict(peakJobCommitBytes=EXPECTED_JOB+348160))
        f=base.Fixture(self,[first,base.completed(2)]);f.free=10*GIB
        result=f.queue.run()
        self.assertEqual(subject.JOB_BYTES,EXPECTED_JOB)
        self.assertEqual(result['state'],'COMPLETE')
        self.assertEqual([row['job_gib']for row in f.supervisors],[6.,6.])
        self.assertEqual(result['reload_commit_growth_bytes'],EXPECTED_JOB)
        self.assertEqual(result['reload_commit_forecast_kind'],'configured-hard-job-cap-new-allocation')
        self.assertEqual(result['maximum_reported_job_peak_commit_bytes'],EXPECTED_JOB+348160)
        self.assertEqual(result['reload_resident_target_bytes'],int(3.19*GIB))
        self.assertTrue(all((row['resident_gib'],row['timeout'],row['blender_threads'])==(3.,300.,2)
                            for row in f.supervisors))

    def test_reload_commit_projection_requires_six_gib_plus_four_and_quarter(self):
        first=base.yielded();first['maximumObservedParent_peak_ws']=int(3.19*GIB)
        f=base.Fixture(self,[first,base.completed(1)],target_phases=1);f.free=10*GIB
        observe=f.observe;low=[];high=[]
        def constrained():
            value=observe()
            if f.queue.attempts:
                deficient=len(low)<12
                (low if deficient else high).append(f.now)
                free=EXPECTED_JOB+17*GIB//4-(1 if deficient else 0)
                value=replace(value,process_available_commit_bytes=free,system_available_commit_bytes=free,
                              system_commit_total_bytes=64*GIB-free)
            return value
        f.queue.observe_host=constrained
        self.assertEqual(f.queue.run()['state'],'COMPLETE')
        self.assertGreaterEqual(len(low),12);self.assertGreaterEqual(len(high),9)
        launches=[value for name,value in f.log if name=='launch']
        self.assertGreaterEqual(launches[1],high[0]+2.)

    def test_physical_reserves_bootstrap_and_projected_floor_are_unchanged(self):
        first=base.yielded();first['maximumObservedParent_peak_ws']=int(3.19*GIB)
        f=base.Fixture(self,[first,base.completed(1)],target_phases=1);f.free=10*GIB
        settings=f.queue.policy.settings
        for prefix in ('physical','commit'):
            self.assertEqual(tuple(getattr(settings,prefix+'_'+kind+'_bytes')for kind in ('critical','pause','resume')),
                             (2*GIB,4*GIB,11*GIB//2))
        self.assertEqual((settings.burst_margin_bytes,settings.recovery_dwell_seconds),(GIB//4,2.))
        self.assertEqual((f.queue.reload_resident_bytes,f.queue.reload_commit_bytes),(256*2**20,256*2**20))
        observe=f.observe;low=[];high=[]
        def constrained():
            value=observe()
            if f.queue.attempts:
                deficient=len(low)<12;(low if deficient else high).append(f.now)
                value=replace(value,available_physical_bytes=int(3.19*GIB)+17*GIB//4-(1 if deficient else 0))
            return value
        f.queue.observe_host=constrained
        self.assertEqual(f.queue.run()['state'],'COMPLETE')
        self.assertGreaterEqual(len(low),12);self.assertGreaterEqual(len(high),9)

    def test_critical_or_unclosed_attempt_never_gets_retry_credit_or_reload_learning(self):
        for unclosed in (False,True):
            value=base.actual_critical_supervision_shape()
            if unclosed:value['ownedJobCloseCompleted']=False
            f=base.Fixture(self,[value,base.completed(1)],target_phases=1)
            with self.assertRaises(subject.AdaptiveExportQueueError):f.queue.run()
            self.assertEqual((len(f.supervisors),f.queue.done),(1,0));self.assertFalse(f.proofs)
            self.assertEqual(f.queue.reload_commit_bytes,256*2**20)
            self.assertIs(f.queue.summary()['closure_pending'],unclosed)

    def test_production_authority_requires_matching_reviewed_six_gib_export_record(self):
        import resource_safety
        hold=dict(schema='cat-export-resource-safety-hold/1',active=False,
            workEnvelope=dict(schema='cat-adaptive-export-phase-work-envelope/1',stage='adaptive-export-phase',
                maxJobBytes=EXPECTED_JOB,maxResidentBytes=3*GIB,maxTimeoutSeconds=300,blenderThreads=2,
                cyclesAllocationLog=True,allowedWorkers=[dict(
                    path='runtime/cataphract-fast-export-20261102/action_export.py',sha256='a'*64)]),
            adaptiveMemory=dict(enabled=True,policySha256='a'*64,pressureGateSha256='a'*64))
        with patch.object(resource_safety,'require_released_hold',return_value=hold), \
             patch.object(subject,'_sha',return_value='a'*64):
            self.assertEqual(subject.production_authority()['workEnvelope']['maxJobBytes'],EXPECTED_JOB)
            for bad in (21*GIB//4,EXPECTED_JOB+1,True):
                with self.subTest(budget=bad):
                    hold['workEnvelope']['maxJobBytes']=bad
                    with self.assertRaises(ValueError):subject.production_authority()


if __name__=='__main__':unittest.main()
