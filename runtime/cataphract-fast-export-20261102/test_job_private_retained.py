"""Pure held-process lifecycle controls; native API results are injected.

The nonzero exited charge (73728) is the independently observed tiny Windows
case. These doubles qualify guards and arithmetic, not Windows API behavior.
"""
import unittest
from job_private_commit import JobPrivateCommitSampler


class Retained:
    def __init__(self, transition=None):
        self.dead = transition is None
        self.transition = transition
        self.closed = []; self.censuses = 0; self.identities = {}; self.memberships = {}
        self.charge = 73728; self.counter_error = self.membership_error = None
        self.foreign = self.bad_pid = self.bad_creation = self.changed_creation = self.resurrect = self.close_error = False
        self.private_reads = []

    def job_pids(self, job):
        assert job == 7
        self.censuses += 1
        return [10,20]

    def open_process(self, pid): return pid

    def identity(self, handle):
        n = self.identities.get(handle,0)+1; self.identities[handle] = n
        if handle == 20 and self.transition == 'final-identity' and n == 2: self.dead = True
        return dict(pid=30 if handle == 20 and self.bad_pid else handle,
            creation_filetime=(0 if self.bad_creation else 120+(1 if self.changed_creation and n > 1 else 0)) if handle == 20 else 110,
            live=(not self.dead or (self.resurrect and n > 1)) if handle == 20 else True)

    def membership(self, handle, job):
        assert job == 7
        if handle == 20:
            if self.membership_error: raise OSError(self.membership_error,'controlled membership API error')
            n = self.memberships.get(handle,0)+1; self.memberships[handle] = n
            if ((self.transition == 'initial-membership' and n == 1) or
                    (self.transition == 'final-membership' and n == 2)):
                self.dead = True
                return False
            return not self.foreign
        return True

    def private(self, handle):
        self.private_reads.append(handle)
        if handle == 20:
            if self.transition == 'private': self.dead = True
            if self.counter_error: raise OSError(self.counter_error,'controlled retained counter error')
            return self.charge
        return 100 if self.dead else 1000

    def close_process(self, handle):
        self.closed.append(handle)
        if handle == 20 and self.close_error: raise OSError(5,'controlled handle-close failure')


class Tests(unittest.TestCase):
    def reader(self, api, clock=lambda:1.):
        return JobPrivateCommitSampler(7,10,api=api,clock=clock)

    def test_retained_signaled_member_counts_nonzero_private_charge(self):
        api=Retained(); row=self.reader(api).sample()
        self.assertEqual(row['private_commit_bytes'],73828)
        self.assertEqual(row['members'][1],dict(pid=20,creation_filetime=120,private_commit_bytes=73728,live=False))
        self.assertEqual(row['before_pids'],[10,20]);self.assertEqual(row['after_pids'],[10,20])
        self.assertEqual(row['census_attempts'],1);self.assertEqual(row['discarded_censuses'],[])
        self.assertEqual(api.closed,[10,20]);self.assertFalse(row['atomic_kernel_job_charge'])

    def test_live_to_signaled_retained_discards_pass_before_fresh_count(self):
        for stage in ('initial-membership','private','final-identity','final-membership'):
            with self.subTest(stage=stage):
                api=Retained(stage);row=self.reader(api).sample()
                self.assertEqual(row['private_commit_bytes'],73828)  # Discards the earlier root1000.
                self.assertEqual(row['census_attempts'],2)
                self.assertEqual(row['discarded_censuses'][0]['before_pids'],[10,20])
                self.assertEqual(row['discarded_censuses'][0]['after_pids'],[10,20])
                self.assertEqual(api.closed,[10,20,10,10,20])

    def test_signaled_foreign_member_is_not_counted_or_ignored(self):
        api=Retained();api.foreign=True
        with self.assertRaisesRegex(ValueError,'without exact Job membership'):self.reader(api).sample()
        self.assertEqual(api.private_reads,[10]);self.assertEqual(api.closed,[10,20])

    def test_signaled_counter_access_and_unsupported_errors_are_fatal(self):
        for code in (5,6,50):
            with self.subTest(code=code):
                api=Retained();api.counter_error=code
                with self.assertRaises(OSError)as error:self.reader(api).sample()
                self.assertEqual(error.exception.errno,code)
                self.assertEqual(api.censuses,1);self.assertEqual(api.closed,[10,20])

    def test_persistent_supported_exit_error_never_fabricates_zero_and_stops_after_three(self):
        for code in (87,299):
            with self.subTest(code=code):
                api=Retained();api.counter_error=code
                with self.assertRaisesRegex(ValueError,'after 3 attempts'):self.reader(api).sample()
                self.assertEqual(api.private_reads.count(20),3)
                self.assertEqual(api.censuses,6);self.assertEqual(api.closed,[10,20,10]*3)

    def test_retained_retries_keep_shared_half_second_budget(self):
        api=Retained();api.counter_error=87;ticks=iter((1.,1.5001))
        with self.assertRaisesRegex(ValueError,'stale or clock invalid'):self.reader(api,lambda:next(ticks)).sample()
        self.assertEqual(api.private_reads.count(20),1)

    def test_invalid_retained_counter_fails_without_retry(self):
        for charge in (-1,True,1.5):
            with self.subTest(charge=charge):
                api=Retained();api.charge=charge
                with self.assertRaisesRegex(ValueError,'counter invalid'):self.reader(api).sample()
                self.assertEqual(api.censuses,1);self.assertEqual(api.closed,[10,20])

    def test_invalid_or_reused_retained_identity_fails(self):
        for field in ('bad_pid','bad_creation','changed_creation','resurrect'):
            with self.subTest(field=field):
                api=Retained();setattr(api,field,True)
                with self.assertRaisesRegex(ValueError,'identity'):self.reader(api).sample()
                self.assertEqual(api.censuses,1);self.assertEqual(api.closed,[10,20])

    def test_membership_api_error_remains_fatal(self):
        api=Retained();api.membership_error=5
        with self.assertRaises(OSError)as error:self.reader(api).sample()
        self.assertEqual(error.exception.errno,5);self.assertEqual(api.closed,[10,20])

    def test_close_failure_is_fatal_before_any_successful_bookend(self):
        api=Retained();api.close_error=True
        with self.assertRaises(OSError)as error:self.reader(api).sample()
        self.assertEqual(error.exception.errno,5);self.assertEqual(api.censuses,1)


if __name__=='__main__':unittest.main()
