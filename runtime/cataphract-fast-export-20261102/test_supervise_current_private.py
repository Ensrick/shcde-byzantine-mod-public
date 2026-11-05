"""Real W supervisor/current policy; fake host/child/Job/current-reader only."""
from pathlib import Path
import sys
import types
import hashlib
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'runtime/cataphract-fast-export-20261102').is_dir())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
POLICY=FAST/'adaptive_memory.py' if HERE==FAST else HERE.parent/'current_private_policy_source/adaptive_memory.py'
HELPER=FAST/'job_private_commit.py' if HERE==FAST else HERE.parent/'current_job_counter_source/job_private_commit.py'
sys.path.insert(0,str(FAST))
import test_supervise as legacy
import test_supervise_adaptive as base

# Execute candidate bytes at their intended canonical location; no install/copy.
subject=types.ModuleType('cat_current_private_supervisor_tests')
subject.__file__=str(FAST/'supervise.py')
exec(compile((HERE/'supervise.py').read_bytes(),subject.__file__,'exec'),subject.__dict__)
base.subject=legacy.subject=subject
MIB,GIB=2**20,2**30


class Tests(unittest.TestCase):
    save_hold=base.ProductionAdaptiveSupervisorTests.save_hold
    assert_before_probe=base.ProductionAdaptiveSupervisorTests.assert_before_probe
    assert_retired=base.ProductionAdaptiveSupervisorTests.assert_retired
    run_case=base.ProductionAdaptiveSupervisorTests.run_case

    def setUp(self):
        base.ProductionAdaptiveSupervisorTests.setUp(self)
        for name,value in (('ADAPTIVE_POLICY_PATH',POLICY),('JOB_PRIVATE_PATH',HELPER)):
            p=patch.object(subject,name,value);p.start();self.addCleanup(p.stop)
        self.hold['adaptiveMemory']['policySha256']=hashlib.sha256(POLICY.read_bytes()).hexdigest()
        self.save_hold()
        self.current=[16*MIB];self.reader_calls=0;self.runtime_calls=0
        self.mode='valid'

    def supervisor(self,**changes):
        pilot=base.ProductionAdaptiveSupervisorTests.supervisor(self,**changes)
        owner=self
        class Reader:
            def __init__(self,job,pid,**unused):self.job,self.pid=job,pid
            def sample(self):
                owner.reader_calls+=1
                started=(owner.root/'run/START').exists()
                if started:owner.runtime_calls+=1
                if owner.mode=='unavailable':raise OSError('current reader unavailable')
                if owner.mode=='race' and started:
                    owner.boundary.child.code=0
                    raise ValueError('root disappeared during census')
                if owner.mode=='exit-no-query' and started:raise AssertionError('Queried exited root')
                value=owner.current[min(owner.reader_calls-1,len(owner.current)-1)]
                return dict(schema='cat-job-private-commit-sum/1',accounting='wrong' if owner.mode=='unknown' else 'job-member-current-private-sum',
                    job_handle=self.job,private_commit_bytes=value,members=[dict(pid=self.pid,creation_filetime=1,private_commit_bytes=value)],
                    before_pids=[self.pid],after_pids=[self.pid],observed_monotonic_seconds=owner.boundary.now,
                    query_seconds=.001,atomic_kernel_job_charge=False)
        p=patch.object(pilot._job_private_module,'JobPrivateCommitSampler',Reader)
        p.start();self.addCleanup(p.stop)
        return pilot

    def test_declining_current_is_valid_and_high_historical_peak_is_audit_only(self):
        self.current=[48*MIB,32*MIB,16*MIB]
        self.boundary.job_peak=21*2**28+4096
        record=self.run_case()
        self.assertEqual(record['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        adaptive=record['adaptiveMemory']
        self.assertEqual(adaptive['commitAccounting'],'job-member-current-private-sum')
        self.assertEqual(adaptive['lastObservation']['observed_job_commit_bytes'],16*MIB)
        self.assertEqual(adaptive['maximumObservedCurrentPrivateBytes'],48*MIB)
        self.assertGreater(adaptive['lastJobUsage']['peakJobCommitBytes'],record['hardJobCommitLimitBytes'])
        self.assert_retired(record)

    def test_current_estimate_above_cap_is_still_critical(self):
        self.current=[21*2**28+4096]
        record=self.run_case()
        self.assertEqual(record['state'],'STOPPED_BY_GUARD')
        self.assertEqual(record['reason'],'adaptive-critical: critical-pressure-or-job-cap')
        self.assertFalse(record['startedTokenIssued'])
        self.assert_retired(record)

    def test_inaccessible_reader_fails_closed_without_peak_fallback(self):
        self.mode='unavailable';record=self.run_case()
        self.assertEqual(record['state'],'FAILED');self.assertIn('current reader unavailable',record['error'])
        self.assertFalse(record['startedTokenIssued']);self.assert_retired(record)

    def test_unknown_counter_contract_fails_closed(self):
        self.mode='unknown';record=self.run_case()
        self.assertEqual(record['state'],'FAILED');self.assertIn('Unsupported current-private',record['error'])
        self.assertFalse(record['startedTokenIssued']);self.assert_retired(record)

    def test_natural_exit_is_checked_before_querying_empty_job(self):
        self.mode='exit-no-query'
        self.boundary.runtime_hook=lambda:setattr(self.boundary.child,'code',0)
        record=self.run_case()
        self.assertEqual(record['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertEqual(self.runtime_calls,0);self.assert_retired(record)

    def test_exit_during_query_preserves_ordinary_parent_proof_path(self):
        self.mode='race';record=self.run_case()
        self.assertEqual(record['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertIn('root disappeared',record['adaptiveMemory']['postExitCounterError'])
        self.assertFalse(record['adaptiveYielded']);self.assert_retired(record)

    def test_counter_source_change_refuses_before_probe(self):
        owned=self.root/'current_copy.py';owned.write_bytes(HELPER.read_bytes())
        with patch.object(subject,'JOB_PRIVATE_PATH',owned):
            pilot=self.supervisor();owned.write_bytes(owned.read_bytes()+b'\n# changed\n')
            with self.assertRaisesRegex(ValueError,'identities cannot change'):pilot.validate_work_envelope()
        self.assert_before_probe()


if __name__=='__main__':unittest.main()
