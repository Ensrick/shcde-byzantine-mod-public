"""Controlled held-handle exits; no native handle, process or Job is created."""
import types
import unittest
from job_private_commit import JobPrivateCommitSampler, NativeApi


class Fake:
    def __init__(self, stage='initial-identity', code=None):
        self.stage, self.code = stage, code
        self.dead = False
        self.identities, self.memberships, self.closed = {}, {}, []
        self.censuses = 0
        self.keep_member = self.live_failure = self.bad_identity = self.reused = False
        self.close_failure = self.bad_counter = self.proof_failure = self.bad_creation = False

    def job_pids(self, job):
        assert job == 7
        self.censuses += 1
        return [10, 20] if not self.dead or self.keep_member else [10]

    def open_process(self, pid): return pid

    def trigger(self):
        self.dead = not self.live_failure
        if self.code is not None: raise OSError(self.code, 'controlled read failure')

    def identity(self, handle):
        n = self.identities.get(handle, 0) + 1
        self.identities[handle] = n
        if handle == 20:
            if self.stage == 'initial-identity' and n == 1: self.trigger()
            if self.stage == 'final-identity' and n == 2: self.trigger()
            if self.proof_failure and self.dead and n > 1: raise OSError(5, 'proof access denied')
        return dict(pid=(30 if self.bad_identity and handle == 20 else handle),
            creation_filetime=0 if self.bad_creation and handle == 20 else handle+100+(1 if self.reused and self.dead and n > 1 else 0),
            live=not self.dead if handle == 20 else True)

    def membership(self, handle, job):
        n = self.memberships.get(handle, 0) + 1
        self.memberships[handle] = n
        if handle == 20 and ((self.stage == 'initial-membership' and n == 1) or
                             (self.stage == 'final-membership' and n == 2)):
            self.trigger()
            return False
        return True

    def private(self, handle):
        if handle == 20 and self.stage == 'private':
            self.trigger()
            return -1 if self.bad_counter else 20
        return 1000 if handle == 10 and not self.dead else 10

    def close_process(self, handle):
        self.closed.append(handle)
        if handle == 20 and self.close_failure: raise OSError(5, 'close failed')


class Tests(unittest.TestCase):
    def reader(self, api, ticks=None):
        ticks = iter(ticks) if ticks else None
        return JobPrivateCommitSampler(7, 10, api=api,
            clock=(lambda: next(ticks)) if ticks else (lambda: 1.))

    def test_all_held_exit_boundaries_discard_complete_pass_and_retry(self):
        for stage, code in (('initial-identity', None), ('initial-identity', 87),
                ('initial-membership', None), ('initial-membership', 87),
                ('private', None), ('private', 87), ('private', 299),
                ('final-identity', 87), ('final-membership', None), ('final-membership', 87)):
            with self.subTest(stage=stage, code=code):
                api = Fake(stage, code)
                row = self.reader(api).sample()
                self.assertEqual(row['private_commit_bytes'], 10)
                self.assertEqual(row['before_pids'], [10])
                self.assertEqual(row['before_pids'], row['after_pids'])
                self.assertEqual(row['census_attempts'], 2)
                self.assertEqual(row['discarded_censuses'][0]['before_pids'], [10, 20])
                self.assertEqual(row['discarded_censuses'][0]['after_pids'], [10])
                self.assertEqual(api.closed, [10, 20, 10, 10])

    def test_live_foreign_membership_is_fatal(self):
        api = Fake('initial-membership'); api.live_failure = True
        with self.assertRaisesRegex(ValueError, 'membership differs'): self.reader(api).sample()
        self.assertEqual(api.censuses, 1); self.assertEqual(api.closed, [10, 20])

    def test_signaled_retained_member_requires_fresh_full_pass_and_counts_charge(self):
        api = Fake('initial-membership'); api.keep_member = True
        row = self.reader(api).sample()
        self.assertEqual(row['private_commit_bytes'], 20)
        self.assertEqual(row['census_attempts'], 2)
        self.assertEqual(row['before_pids'], [10,20]); self.assertEqual(row['after_pids'], [10,20])
        self.assertFalse(row['members'][1]['live'])

    def test_invalid_or_changed_creation_identity_never_retries(self):
        for field in ('bad_identity', 'bad_creation', 'reused'):
            with self.subTest(field=field):
                api = Fake('private'); setattr(api, field, True)
                with self.assertRaisesRegex(ValueError, 'identity'): self.reader(api).sample()
                self.assertEqual(api.censuses, 1)
                self.assertEqual(api.closed, [10, 20])

    def test_access_invalid_handle_and_unsupported_errors_remain_fatal_after_exit(self):
        for code in (5, 6, 50):
            with self.subTest(code=code):
                api = Fake('private', code)
                with self.assertRaises(OSError) as raised: self.reader(api).sample()
                self.assertEqual(raised.exception.errno, code)
                self.assertEqual(api.censuses, 1)
                self.assertTrue(any('phase' in n and 'private' in n for n in raised.exception.__notes__))

    def test_invalid_counter_is_not_reclassified_even_if_member_exited(self):
        api = Fake('private'); api.bad_counter = True
        with self.assertRaisesRegex(ValueError, 'counter invalid'): self.reader(api).sample()
        self.assertEqual(api.censuses, 1)

    def test_exit_proof_api_failure_is_fatal(self):
        api = Fake('private', 87); api.proof_failure = True
        with self.assertRaises(OSError) as raised: self.reader(api).sample()
        self.assertEqual(raised.exception.errno, 5)
        self.assertEqual(api.censuses, 1)

    def test_root_exit_cannot_be_reclassified(self):
        api = Fake(); original = api.identity
        def root_exit(handle):
            row = original(handle)
            if handle == 10: row['live'] = False
            return row
        api.identity = root_exit
        with self.assertRaisesRegex(ValueError, 'identity or membership'): self.reader(api).sample()
        self.assertEqual(api.censuses, 1); self.assertEqual(api.closed, [10])

    def test_discarded_pass_close_failure_is_fatal(self):
        api = Fake(); api.close_failure = True
        with self.assertRaises(OSError) as raised: self.reader(api).sample()
        self.assertEqual(raised.exception.errno, 5)
        self.assertEqual(api.censuses, 1); self.assertEqual(api.closed, [10, 20])

    def test_exit_retry_shares_original_half_second_budget(self):
        api = Fake()
        with self.assertRaisesRegex(ValueError, 'stale or clock invalid'):
            self.reader(api, (1., 1.5)).sample()
        self.assertEqual(api.censuses, 2); self.assertEqual(api.closed, [10, 20, 10])

    def test_native_wait_failure_is_not_a_signaled_exit(self):
        api = NativeApi.__new__(NativeApi)
        def times(handle, creation, ended, kernel, user):
            creation._obj.dwLowDateTime = 120
            return 1
        for status in (0, 258, 0xffffffff, 128):
            api.k = types.SimpleNamespace(GetProcessId=lambda h: 20,
                GetProcessTimes=times, WaitForSingleObject=lambda h, timeout: status)
            with self.subTest(status=status):
                if status in (0, 258): self.assertIs(api.identity(20)['live'], status == 258)
                else:
                    with self.assertRaisesRegex(ValueError, 'wait failed'): api.identity(20)


if __name__ == '__main__': unittest.main()
