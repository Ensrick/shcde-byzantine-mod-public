"""Bounded causal membership-race tests; explicit fake OS API, no native work."""
import unittest
from job_private_commit import JobPrivateCommitSampler


class Fake:
    def __init__(self, censuses):
        self.censuses=list(censuses);self.census_calls=0;self.closed=[];self.opened=[]
        self.charges={10:10,20:20,30:30};self.gone=None;self.code=87;self.root_live=True
        self.bad_counter=False;self.foreign=False
    def job_pids(self,job):
        assert job==7;self.census_calls+=1
        return self.censuses[min(self.census_calls-1,len(self.censuses)-1)]
    def open_process(self,pid):
        self.opened.append(pid)
        if pid==self.gone:self.gone=None;raise OSError(self.code,'Controlled open failure')
        return pid
    def identity(self,h):return dict(pid=h,creation_filetime=100+h,live=self.root_live if h==10 else True)
    def membership(self,h,job):return not self.foreign
    def private(self,h):
        if self.bad_counter:return -1
        # First abandoned pass deliberately differs from the stable pass.
        return self.charges[h]*(100 if self.census_calls==1 else 1)
    def close_process(self,h):self.closed.append(h)


class Tests(unittest.TestCase):
    def reader(self,api,ticks=None):
        iterator=iter(ticks) if ticks is not None else None
        return JobPrivateCommitSampler(7,10,api=api,clock=(lambda:next(iterator)) if iterator else (lambda:1.))
    def test_transient_membership_churn_returns_only_fresh_complete_sum(self):
        api=Fake([[10,20],[10,20,30],[10,20,30],[10,20,30]])
        r=self.reader(api).sample()
        self.assertEqual(r['private_commit_bytes'],60);self.assertEqual(r['census_attempts'],2)
        self.assertEqual(r['before_pids'],r['after_pids']);self.assertEqual(r['before_pids'],[10,20,30])
        self.assertEqual(r['discarded_censuses'],[dict(attempt=1,before_pids=[10,20],after_pids=[10,20,30],reason='membership-bookends-differ')])
        self.assertEqual(api.closed,[10,20,10,10,20,30])
    def test_gone_before_open_requires_changed_census_and_retries_fresh(self):
        api=Fake([[10,20],[10],[10],[10]]);api.gone=20
        r=self.reader(api).sample()
        self.assertEqual(r['private_commit_bytes'],10);self.assertEqual(r['census_attempts'],2)
        self.assertEqual(r['discarded_censuses'][0]['before_pids'],[10,20])
        self.assertEqual(r['discarded_censuses'][0]['after_pids'],[10])
        self.assertEqual(api.closed,[10,10,10])
    def test_persistent_churn_stops_after_exactly_three_full_attempts(self):
        api=Fake([[10,20],[10,20,30]]*3)
        with self.assertRaisesRegex(ValueError,'after 3 attempts') as error:self.reader(api).sample()
        self.assertEqual(api.census_calls,6)
        self.assertIn('before_pids',str(error.exception));self.assertIn('after_pids',str(error.exception))
        self.assertEqual(api.closed,[10,20,10]*3)
    def test_attempts_share_half_second_budget_and_cannot_reset_it(self):
        api=Fake([[10,20],[10,20,30]]*3)
        with self.assertRaisesRegex(ValueError,'stale or clock invalid'):
            self.reader(api,[1.,1.2,1.4,1.5001]).sample()
        self.assertEqual(api.census_calls,6)
    def test_churn_at_budget_edge_does_not_start_another_census(self):
        api=Fake([[10,20],[10,20,30]])
        with self.assertRaisesRegex(ValueError,'stale or clock invalid'):
            self.reader(api,[1.,1.5]).sample()
        self.assertEqual(api.census_calls,2)
    def test_access_failure_and_unproven_gone_never_retry(self):
        for code,census in ((5,[[10,20],[10]]),(87,[[10,20],[10,20]])):
            api=Fake(census);api.gone=20;api.code=code
            with self.subTest(code=code),self.assertRaises(OSError):self.reader(api).sample()
            self.assertEqual(api.census_calls,1 if code==5 else 2)
    def test_root_must_still_be_live_before_retry(self):
        api=Fake([[10,20],[10,20,30]]);original=api.job_pids
        def exit_root(job):
            value=original(job)
            if api.census_calls==2:api.root_live=False
            return value
        api.job_pids=exit_root
        with self.assertRaisesRegex(ValueError,'root'):self.reader(api).sample()
        self.assertEqual(api.census_calls,2)
    def test_identity_and_counter_errors_are_not_membership_retries(self):
        for field in ('foreign','bad_counter'):
            api=Fake([[10,20],[10,20,30]]);setattr(api,field,True)
            with self.subTest(field=field),self.assertRaises(ValueError):self.reader(api).sample()
            self.assertEqual(api.census_calls,1);self.assertEqual(api.closed,[10])
    def test_reused_root_between_attempts_is_fatal(self):
        api=Fake([[10,20],[10,20,30]]);original=api.identity
        def reused(handle):
            row=original(handle)
            if api.census_calls>=2:row['creation_filetime']+=1
            return row
        api.identity=reused
        with self.assertRaisesRegex(ValueError,'root'):self.reader(api).sample()
        self.assertEqual(api.census_calls,2)


if __name__=='__main__':unittest.main()
