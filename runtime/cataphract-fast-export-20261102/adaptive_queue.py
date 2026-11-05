"""Pure three-chunk qualification coordinator; no process or file operations.

The closure callback owns current source/session/checkpoint authentication and
must prove child exit and Job closure. Pin checks here validate bounded shape,
not file authority. Only the actual parent proof writer can mint resume credit.
"""
from copy import deepcopy
from dataclasses import dataclass
import math
import re
import time

from adaptive_memory import AdaptiveMemoryPolicy, BoundedMemoryRequest, MemoryObservation

MIB = 2**20
MAX_ATTEMPTS, TARGET_CHUNKS, WAIT_SECONDS, SAMPLE_SECONDS = 4, 3, 30., .25


class AdaptiveQueueError(RuntimeError):
    pass


def need(value, message):
    if not value: raise AdaptiveQueueError(message)


def checked_pin(value):
    need(type(value) is dict and set(value) == {"path", "bytes", "sha256"}
        and type(value["path"]) is str and 0 < len(value["path"]) <= 4096
        and type(value["bytes"]) is int and 0 < value["bytes"] <= 16384
        and type(value["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", value["sha256"]),
        "Bounded existing provenance pin required")
    return dict(value)


@dataclass(frozen=True)
class VerifiedAttempt:
    process_exited: bool
    job_closed: bool
    status: str
    completed_chunks: int = 0
    checkpoint: object = None


class AdaptiveChunkRunner:
    """Wait only outside a positively closed attempt; never suspend a worker."""
    def __init__(self, *, policy, request, observe_host, launch_attempt,
                 verify_closed_and_checkpoint, write_parent_proof, stop_requested,
                 clock=time.monotonic, sleep=time.sleep):
        need(type(policy) is AdaptiveMemoryPolicy and type(request) is BoundedMemoryRequest
            and (request.resident_target_bytes, request.commit_growth_bytes) == (64*MIB, 128*MIB),
            "Exact tiny qualification policy/request required")
        for callback in (observe_host, launch_attempt, verify_closed_and_checkpoint, write_parent_proof,
                         stop_requested, clock, sleep):
            need(callable(callback), "Explicit callable queue boundary required")
        self.policy, self.request = policy, request
        self.observe_host, self.launch_attempt = observe_host, launch_attempt
        self.verify_closed_and_checkpoint, self.write_parent_proof = verify_closed_and_checkpoint, write_parent_proof
        self.stop_requested, self.clock, self.sleep = stop_requested, clock, sleep
        self.state, self.completed_chunks, self.attempts = "READY", 0, 0
        self.resume_proof, self.wait_seconds, self.events, self._last_now = None, 0., [], None

    def _now(self):
        now = self.clock()
        need(type(now) in (int, float) and math.isfinite(now) and now >= 0
            and (self._last_now is None or now >= self._last_now), "Invalid queue clock")
        self._last_now = now
        return now

    def _stop(self):
        value = self.stop_requested()
        need(type(value) is bool, "Explicit own-STOP boolean required")
        if value: self.state = "STOPPED"
        return value

    def _event(self, state):
        self.state = state
        self.events.append(dict(state=state, attempts=self.attempts, completed_chunks=self.completed_chunks))

    def _wait(self):
        began = self._now()
        deadline = began+max(0., WAIT_SECONDS-self.wait_seconds)
        self._event("WAITING")
        try:
            while True:
                if self._stop(): return False
                if self._now() >= deadline:
                    self._event("WAIT_TIMEOUT"); return False
                sample = self.observe_host()
                need(type(sample) is MemoryObservation and sample.own_working_set_bytes == 0
                    and sample.observed_job_commit_bytes == 0 and sample.job_limit_bytes == 128*MIB,
                    "Waiting requires fresh whole-host telemetry with no owned child memory")
                now = self._now()
                if self._stop(): return False
                decision = self.policy.decide(sample, self.request, now, quiesced=True)
                need(not decision.fatal, "Fatal admission: "+decision.reason)
                if now >= deadline:
                    self._event("WAIT_TIMEOUT"); return False
                if decision.allowed: return True
                self.sleep(min(SAMPLE_SECONDS, deadline-now))
        finally:
            self.wait_seconds += self._now()-began

    def _accept(self, verified, outcome):
        need(type(verified) is VerifiedAttempt and verified.process_exited is True and verified.job_closed is True,
            "Verified child exit and Job closure required before credit or waiting")
        need(type(verified.status) is str, "Explicit verified attempt status required")
        if verified.status == "critical":
            self._event("CRITICAL"); return False
        need(type(verified.status) is str and verified.status in ("complete", "memory-yield")
            and type(verified.completed_chunks) is int
            and self.completed_chunks <= verified.completed_chunks <= TARGET_CHUNKS,
            "Invalid, incomplete or regressed verified attempt")
        need(verified.status != "complete" or verified.completed_chunks == TARGET_CHUNKS,
            "Complete qualification requires all three verified chunks")
        if verified.completed_chunks > self.completed_chunks:
            checkpoint = checked_pin(verified.checkpoint)
            proof = checked_pin(self.write_parent_proof(checkpoint, outcome))
            self.resume_proof, self.completed_chunks = proof, verified.completed_chunks
            self._event("CHECKPOINTED")
        return True

    def run(self):
        need(self.state == "READY", "A qualification queue can run only once")
        try:
            self.policy.request_quiescence()
            while self.attempts < MAX_ATTEMPTS:
                if not self._wait() or self._stop(): break
                self.attempts += 1
                self._event("RUNNING")
                outcome = self.launch_attempt(deepcopy(self.resume_proof))
                verified = self.verify_closed_and_checkpoint(outcome)
                if not self._accept(verified, outcome): break
                if self.completed_chunks == TARGET_CHUNKS:
                    self._event("COMPLETE"); break
                if self._stop(): break
                self.policy.request_quiescence()
            else:
                self._event("ATTEMPT_LIMIT")
        except BaseException:
            self._event("FAILED")
            raise
        return dict(state=self.state, completed_chunks=self.completed_chunks, attempts=self.attempts,
            events=deepcopy(self.events), resume_proof=deepcopy(self.resume_proof), wait_seconds=self.wait_seconds)
