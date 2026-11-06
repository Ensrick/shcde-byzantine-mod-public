"""Pure sampler failure boundaries; never opens an OS handle or native Job."""
import unittest
from job_private_commit import JobPrivateCommitSampler, ACCOUNTING


class Fake:
    def __init__(self):
        self.pids, self.after, self.charge = [10, 20], None, {10:100, 20:200}
        self.censuses, self.closed, self.identities = 0, [], {}
        self.foreign = self.exited = self.reused = self.inaccessible = False
    def job_pids(self, handle):
        assert handle == 7; self.censuses += 1
        return self.after if self.censuses%2 == 0 and self.after is not None else self.pids
    def open_process(self, pid):
        if self.inaccessible: raise PermissionError('injected')
        return pid
    def identity(self, handle):
        n = self.identities.get(handle,0); self.identities[handle] = n+1
        return dict(pid=handle, creation_filetime=handle+100+(1 if self.reused and n%2 else 0), live=not self.exited)
    def membership(self, handle, job): return not self.foreign
    def private(self, handle): return self.charge[handle]
    def close_process(self, handle): self.closed.append(handle)


class Tests(unittest.TestCase):
    def reader(self, api, ticks=(1.,1.01)):
        iterator=iter(ticks); return JobPrivateCommitSampler(7,10,api=api,clock=lambda:next(iterator))
    def test_sum_current_declines_without_monotone_peak_rule(self):
        api=Fake(); reader=JobPrivateCommitSampler(7,10,api=api,clock=lambda:1.)
        self.assertEqual(reader.sample()['private_commit_bytes'],300)
        api.charge={10:10,20:20}
        value=reader.sample(); self.assertEqual(value['private_commit_bytes'],30)
        self.assertEqual(value['accounting'],ACCOUNTING); self.assertFalse(value['atomic_kernel_job_charge'])
        self.assertEqual(api.closed,[10,20,10,20])
    def test_churn_refuses(self):
        api=Fake();api.after=[10]
        with self.assertRaises(ValueError):self.reader(api,ticks=(1.,1.01,1.02,1.03)).sample()
        self.assertEqual(api.closed,[10,20,10]*3)
    def test_inaccessible_refuses_instead_of_zero(self):
        api=Fake();api.inaccessible=True
        with self.assertRaises(PermissionError):self.reader(api).sample()
    def test_identity_exit_and_foreign_membership_refuse(self):
        for field in ('reused','exited','foreign'):
            with self.subTest(field=field):
                api=Fake();setattr(api,field,True)
                with self.assertRaises(ValueError):self.reader(api).sample()
                self.assertEqual(api.closed,[10])
    def test_bad_censuses_refuse(self):
        for pids in ([],[20],[10,10],[True],[10]+list(range(20,36))):
            with self.subTest(pids=pids):
                api=Fake();api.pids=pids
                with self.assertRaises(ValueError):self.reader(api).sample()
                self.assertEqual(api.closed,[])
    def test_slow_and_regressed_clock_refuse(self):
        for ticks in ((1.,1.5001),(1.,.9),(1.,float('nan'))):
            with self.subTest(ticks=ticks),self.assertRaises(ValueError):self.reader(Fake(),ticks).sample()
    def test_bad_counter_refuses(self):
        for value in (-1,True,1.2):
            api=Fake();api.charge[10]=value
            with self.subTest(value=value),self.assertRaises(ValueError):self.reader(api).sample()
            self.assertEqual(api.closed,[10])


if __name__=='__main__':unittest.main()
