"""Fake lifecycle where an exited PID stays listed until our handle closes."""
import unittest
from job_private_commit import JobPrivateCommitSampler


class HeldExit:
    def __init__(self,stage='initial-identity'):
        self.stage=stage;self.dead=False;self.child_closed=False
        self.closed=[];self.events=[];self.identities={};self.memberships={}
        self.keep_listed=self.close_failure=False
    def job_pids(self,job):
        self.events.append(('census',self.child_closed))
        return [10] if self.child_closed and not self.keep_listed else [10,20]
    def open_process(self,pid):return pid
    def identity(self,h):
        n=self.identities.get(h,0)+1;self.identities[h]=n
        if h==20 and ((self.stage=='initial-identity' and n==1)or(self.stage=='final-identity'and n==2)):self.dead=True
        return dict(pid=h,creation_filetime=100+h,live=not self.dead if h==20 else True)
    def membership(self,h,job):
        n=self.memberships.get(h,0)+1;self.memberships[h]=n
        if h==20 and ((self.stage=='initial-membership'and n==1)or(self.stage=='final-membership'and n==2)):
            self.dead=True;return False
        return True
    def private(self,h):
        if h==20 and self.stage=='private-error':self.dead=True;raise OSError(87,'controlled exit-time read error')
        return 1000 if h==10 and not self.child_closed else 10
    def close_process(self,h):
        self.closed.append(h);self.events.append(('close',h))
        if h==20:
            if self.close_failure:raise OSError(5,'controlled close failure')
            self.child_closed=True


class Tests(unittest.TestCase):
    def reader(self,api):return JobPrivateCommitSampler(7,10,api=api,clock=lambda:1.)
    def test_positive_exited_identity_is_closed_before_exclusion_and_full_pass_retry(self):
        for stage in ('initial-identity','initial-membership','private-error','final-identity','final-membership'):
            with self.subTest(stage=stage):
                api=HeldExit(stage);row=self.reader(api).sample()
                self.assertEqual(row['private_commit_bytes'],10)  # Never the discarded1000.
                self.assertEqual(row['census_attempts'],2)
                self.assertEqual(row['before_pids'],[10]);self.assertEqual(row['after_pids'],[10])
                self.assertEqual(row['discarded_censuses'][0]['before_pids'],[10,20])
                self.assertEqual(row['discarded_censuses'][0]['after_pids'],[10])
                self.assertEqual(api.closed,[10,20,10,10])
                second=next(i for i,e in enumerate(api.events)if e==('census',True))
                self.assertLess(api.events.index(('close',20)),second)
    def test_exited_pid_still_listed_is_counted_after_stable_owned_counter_read(self):
        api=HeldExit();api.keep_listed=True
        row=self.reader(api).sample()
        self.assertEqual(row['private_commit_bytes'],1010)
        self.assertEqual(row['before_pids'],[10,20]);self.assertEqual(row['after_pids'],[10,20])
        self.assertFalse(row['members'][1]['live'])
        self.assertEqual(api.closed,[10,20]);self.assertEqual(len([e for e in api.events if e[0]=='census']),2)
    def test_failed_handle_close_is_fatal_before_exclusion_query(self):
        api=HeldExit();api.close_failure=True
        with self.assertRaises(OSError)as error:self.reader(api).sample()
        self.assertEqual(error.exception.errno,5)
        self.assertEqual(api.closed,[10,20]);self.assertEqual(len([e for e in api.events if e[0]=='census']),1)


if __name__=='__main__':unittest.main()
