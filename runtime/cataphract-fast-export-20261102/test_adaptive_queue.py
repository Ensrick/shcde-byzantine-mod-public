"""Pure simulated lifetime/pressure controls; no files, processes or native APIs."""
from copy import deepcopy
import unittest

from adaptive_memory import AdaptiveMemoryPolicy, BoundedMemoryRequest, GIB, MemoryObservation
import adaptive_queue as subject


def pin(number):
    return dict(path="owned/proof_"+str(number)+".json", bytes=100, sha256="a"*64)


class Fixture:
    def __init__(self, attempts=()):
        self.now, self.live, self.stopped = 10., False, False
        self.attempts, self.log, self.proofs = list(attempts), [], []
        self.free = lambda: 8*GIB
        self.runner = subject.AdaptiveChunkRunner(policy=AdaptiveMemoryPolicy(),
            request=BoundedMemoryRequest(64*subject.MIB, 128*subject.MIB), observe_host=self.observe,
            launch_attempt=self.launch, verify_closed_and_checkpoint=self.verify,
            write_parent_proof=self.write, stop_requested=lambda:self.stopped,
            clock=lambda:self.now, sleep=self.sleep)

    def observe(self):
        assert not self.live, "Never observe/wait while a child is still live"
        self.log.append(("observe", self.now))
        return MemoryObservation(32*GIB, self.free(), 64*GIB, 32*GIB,
            64*GIB, 32*GIB, 32*GIB, self.now-.02, .01, 0, 0, self.now-.02, 128*subject.MIB)

    def sleep(self, seconds):
        assert not self.live
        assert 0 < seconds <= .5
        self.log.append(("sleep", self.now)); self.now += seconds

    def launch(self, proof):
        assert not self.live
        self.live = True
        self.proofs.append(deepcopy(proof)); self.log.append(("launch", self.now))
        self.now += .1  # A real child lifetime advances the outer clock.
        return self.attempts.pop(0)

    def verify(self, outcome):
        assert self.live
        self.log.append(("verify", self.now))
        self.live = False
        return outcome

    def write(self, checkpoint, outcome):
        assert not self.live
        self.log.append(("proof", self.now))
        self.assert_checkpoint = deepcopy(checkpoint)
        return pin(outcome.completed_chunks)


def yielded(count, checkpoint=True):
    return subject.VerifiedAttempt(True, True, "memory-yield", count, pin(count) if checkpoint else None)


def complete():
    return subject.VerifiedAttempt(True, True, "complete", 3, pin(3))


class AdaptiveQueueTests(unittest.TestCase):
    def test_soft_yields_close_before_credit_wait_and_automatic_resume(self):
        f = Fixture([yielded(1), yielded(2), complete()]); result = f.runner.run()
        self.assertEqual((result["state"], result["completed_chunks"], result["attempts"]), ("COMPLETE", 3, 3))
        self.assertEqual(f.proofs, [None, pin(1), pin(2)])
        launches = [t for event,t in f.log if event == "launch"]
        self.assertTrue(all(b-a >= 2 for a,b in zip(launches, launches[1:])))
        self.assertGreaterEqual(launches[0]-10, 2)
        self.assertEqual([event for event,t in f.log if event in ("launch","verify","proof")],
            ["launch","verify","proof"]*3)

    def test_empty_yield_keeps_last_closed_proof_and_four_attempt_bound(self):
        f = Fixture([yielded(1), yielded(1,False), yielded(1,False), yielded(1,False)])
        result = f.runner.run()
        self.assertEqual((result["state"], result["attempts"], result["completed_chunks"]), ("ATTEMPT_LIMIT",4,1))
        self.assertEqual(result["resume_proof"], pin(1))
        self.assertEqual(f.proofs, [None,pin(1),pin(1),pin(1)])
        self.assertEqual(sum(event == "proof" for event,t in f.log), 1)

    def test_critical_ignores_new_outputs_and_retains_old_verified_prefix(self):
        f = Fixture([yielded(1), subject.VerifiedAttempt(True,True,"critical",3,pin(3))])
        result = f.runner.run()
        self.assertEqual((result["state"], result["attempts"], result["completed_chunks"]), ("CRITICAL",2,1))
        self.assertEqual(result["resume_proof"], pin(1))
        self.assertEqual(f.log[-1][0], "verify")
        self.assertEqual(sum(event == "proof" for event,t in f.log), 1)

    def test_missing_exit_or_job_closure_is_fatal_before_proof_or_retry(self):
        for exited,closed in ((False,True),(True,False),(1,True),(True,1)):
            with self.subTest(exited=exited,closed=closed):
                f = Fixture([subject.VerifiedAttempt(exited,closed,"memory-yield",1,pin(1))])
                with self.assertRaises(subject.AdaptiveQueueError): f.runner.run()
                self.assertEqual(f.runner.attempts,1); self.assertEqual(f.runner.completed_chunks,0)
                self.assertEqual(f.log[-1][0],"verify")

    def test_unknown_source_watchdog_lock_or_incomplete_status_never_retries(self):
        for status in ("invalid-telemetry","source-changed","watchdog","foreign-lock","incomplete"):
            with self.subTest(status=status):
                f = Fixture([yielded(1),subject.VerifiedAttempt(True,True,status,3,pin(3))])
                with self.assertRaises(subject.AdaptiveQueueError): f.runner.run()
                self.assertEqual((f.runner.attempts,f.runner.completed_chunks),(2,1))
                self.assertEqual(f.runner.resume_proof,pin(1)); self.assertEqual(f.log[-1][0],"verify")

    def test_complete_requires_three_and_counts_cannot_regress_or_coerce(self):
        for count,status in ((0,"complete"),(2,"complete"),(4,"memory-yield"),(True,"memory-yield"),(-1,"memory-yield")):
            with self.subTest(count=count,status=status):
                f = Fixture([subject.VerifiedAttempt(True,True,status,count,pin(1))])
                with self.assertRaises(subject.AdaptiveQueueError): f.runner.run()
                self.assertEqual(f.runner.completed_chunks,0)
        f=Fixture([yielded(2),yielded(1)])
        with self.assertRaises(subject.AdaptiveQueueError): f.runner.run()
        self.assertEqual(f.runner.completed_chunks,2)

    def test_no_checkpoint_or_bad_parent_pin_cannot_advance_old_prefix(self):
        for checkpoint in (None,{},dict(pin(2),bytes=True),dict(pin(2),bytes=16385),dict(pin(2),sha256="A"*64)):
            with self.subTest(checkpoint=checkpoint):
                f=Fixture([yielded(1),subject.VerifiedAttempt(True,True,"memory-yield",2,checkpoint)])
                with self.assertRaises(subject.AdaptiveQueueError): f.runner.run()
                self.assertEqual((f.runner.completed_chunks,f.runner.resume_proof),(1,pin(1)))
        f=Fixture([yielded(1),yielded(2)]);old_write=f.runner.write_parent_proof
        f.runner.write_parent_proof=lambda checkpoint,outcome: old_write(checkpoint,outcome) if outcome.completed_chunks==1 else None
        with self.assertRaises(subject.AdaptiveQueueError): f.runner.run()
        self.assertEqual((f.runner.completed_chunks,f.runner.resume_proof),(1,pin(1)))

    def test_proof_tokens_are_detached_from_launch_and_result_mutation(self):
        f=Fixture([yielded(1),yielded(1,False),complete()]);old_launch=f.runner.launch_attempt
        def mutate(proof):
            result=old_launch(proof)
            if proof is not None: proof["sha256"]="b"*64
            return result
        f.runner.launch_attempt=mutate
        result=f.runner.run()
        self.assertEqual(f.proofs,[None,pin(1),pin(1)])
        result["resume_proof"]["sha256"]="c"*64;result["events"].clear()
        self.assertEqual(f.runner.resume_proof,pin(3));self.assertTrue(f.runner.events)

    def test_low_memory_wait_is_bounded_and_does_not_launch(self):
        f=Fixture();f.free=lambda:5*GIB
        result=f.runner.run()
        self.assertEqual((result["state"],result["attempts"],result["wait_seconds"]),("WAIT_TIMEOUT",0,30.))
        self.assertFalse(f.live)

    def test_recovery_dwell_restarts_after_an_intervening_low_sample(self):
        f=Fixture([complete()])
        f.free=lambda:5*GIB if 11 <= f.now < 11.25 else 8*GIB
        result=f.runner.run()
        self.assertEqual(result["state"],"COMPLETE")
        self.assertGreaterEqual(next(t for e,t in f.log if e=="launch"),13.25)

    def test_invalid_reused_or_nonquiescent_telemetry_is_fatal_without_launch(self):
        for mode in ("invalid","reused","owned","job"):
            with self.subTest(mode=mode):
                f=Fixture();first=f.observe();old_observe=f.runner.observe_host
                def observe():
                    if mode=="invalid": return {}
                    if mode=="reused": return first
                    value=old_observe()
                    object.__setattr__(value,"own_working_set_bytes" if mode=="owned" else "observed_job_commit_bytes",1)
                    return value
                f.runner.observe_host=observe
                with self.assertRaises(subject.AdaptiveQueueError):f.runner.run()
                self.assertEqual(f.runner.attempts,0)

    def test_stop_during_wait_or_after_closed_attempt_prevents_next_launch(self):
        f=Fixture();f.stopped=True
        self.assertEqual(f.runner.run()["state"],"STOPPED");self.assertEqual(f.log,[])
        f=Fixture([yielded(1)]);old_verify=f.runner.verify_closed_and_checkpoint
        def stop(outcome):
            result=old_verify(outcome);f.stopped=True;return result
        f.runner.verify_closed_and_checkpoint=stop
        result=f.runner.run()
        self.assertEqual((result["state"],result["attempts"],result["completed_chunks"]),("STOPPED",1,1))
        self.assertFalse(f.live)

    def test_callback_failure_or_invalid_controls_fail_without_blind_retry(self):
        f=Fixture([complete()])
        def reject(outcome):raise RuntimeError("Foreign lock/source refusal")
        f.runner.verify_closed_and_checkpoint=reject
        with self.assertRaisesRegex(RuntimeError,"Foreign lock"):f.runner.run()
        self.assertEqual(f.runner.attempts,1);self.assertIsNone(f.runner.resume_proof)
        f=Fixture();f.runner.stop_requested=lambda:0
        with self.assertRaises(subject.AdaptiveQueueError):f.runner.run()
        self.assertEqual(f.runner.attempts,0)
        f=Fixture([complete()]);f.runner.run()
        with self.assertRaises(subject.AdaptiveQueueError):f.runner.run()


if __name__ == "__main__":unittest.main()
