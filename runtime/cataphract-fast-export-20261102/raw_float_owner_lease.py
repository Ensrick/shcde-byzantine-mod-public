"""Raw-only synchronous attachment to the existing renderer Supervisor.

No Job is opened, inherited, duplicated or closed here. The independent parent
retains its sole outer Job handle. This child-side lease proves parent/child
creation identity before START and supplies bounded progress for that owner.
Imports are inert; construction requires the exact separately released scope.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import time

from raw_float_mode import load_pinned_module, need, parsed, pin, pinned, publish, read_regular


def replace_owned(path, value, *, replace_existing=None):
    """Keep legacy publication by default; the real lease opts into its Native publisher.

    The optional existing-target delegate is trusted, synchronous and called once.
    Initial creation retains Path.replace. Failure preserves pending/target state;
    there is no retry, rollback, cleanup or progress/freshness credit.
    """
    need(replace_existing is None or callable(replace_existing), "Explicit trusted existing-pulse publisher")
    path = Path(path)
    raw = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode() + b"\r\n"
    need(len(raw) <= 4096 and path.parent.resolve() == path.parent and not path.parent.is_symlink(),
         "Bounded owned raw pulse directory")
    pending = path.with_name(path.name + ".pending")
    need(not pending.exists(), "Preserve unexpected pulse temporary")
    with pending.open("xb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    if replace_existing is None:
        pending.replace(path)  # Existing default callers retain their exact operation.
    else:
        try:
            path.lstat()  # Do not mistake a dangling reparse leaf for initial absence.
        except FileNotFoundError:
            pending.replace(path)
        else:
            replace_existing(pending, path)


class RawGuardianLease:
    def __init__(self, descriptor_path, *, safety, scope, source_check):
        safety.require_released_hold()
        self.safety, self.scope, self.check_sources = safety, scope, source_check
        self.descriptor_path = Path(descriptor_path).resolve()
        self.descriptor_pin = pin(self.descriptor_path, 16384)
        self.descriptor = parsed(pinned(self.descriptor_pin, 16384))
        d = self.descriptor
        need(d["schema"] == "cat-raw-float-outer-descriptor/1" and d["sourceRef"] == scope["sourceRef"]
             and d["captureLabel"] in ("A0", "A1") and type(d["nonce"]) is str and len(d["nonce"]) == 32
             and d["parent"]["pid"] == os.getppid(), "Exact current outer guardian descriptor")
        hold = safety.require_released_hold()
        self.owner = hold["rawFloatOwner"]
        need(self.owner == scope["owner"] and self.owner["lease"] == pin(__file__), "Pinned raw lease owner")
        self.native_module = load_pinned_module(self.owner["ownedNative"], "cat_raw_owner_native_child")
        self.api = self.native_module.Native()
        self.parent = self.api.open_proof(d["parent"])
        try:
            self.identity = self.api.identity(self.api.api.GetCurrentProcess())
            need(d["controller"] == self.identity and self.api.member(self.api.api.GetCurrentProcess(), None),
                 "Exact retained controller is already in a guardian Job")
            self._pilot = None
            self._child = None
            self._sequence, self._last_pulse = 0, None
            self._ready = False
            self._gpu_request_seen = False
            self._validation_milestone_attempted = False
            self._check()
        except BaseException as error:
            try: self.parent.close()
            except BaseException as cleanup: error.add_note("Parent proof construction cleanup: " + repr(cleanup))
            raise

    def _check(self, *, deep=True):
        need(self.safety.require_released_hold()["rawFloatOwner"] == self.owner
             and pin(self.descriptor_path, 16384) == self.descriptor_pin, "Raw owner source/descriptor changed")
        if deep:
            self.check_sources()
        need(self.parent.poll() is None and self.api.identity(self.parent.handle) == self.descriptor["parent"],
             "Exact independent raw guardian is no longer live")

    def bind_pilot(self, pilot):
        from action_pilot import FiniteBankCapability
        self._check()
        cap = pilot.bank_capability
        authority=getattr(self.safety,"authority",None)
        if authority is not None:
            need(pilot.raw_a0_authority is authority and cap.raw_a0_authority is authority,
                 "Same explicit authority must own the lease, capability and pilot")
        need(self._pilot is None and type(cap) is FiniteBankCapability
             and pilot._raw_initial_request == (4*2**30, 6*2**30)
             and cap.raw_float_witness_spec == Path(self.descriptor["spec"]["path"])
             and cap.source_ref == self.scope["sourceRef"], "One exact raw pilot per retained lease")
        self._pilot = pilot

    def permit_nested_parent(self):
        need(self._pilot is not None, "Raw lease must bind before nested Job selection")
        self._check()
        # The independent owner verifies exact membership using its original
        # outer Job handle at spawn and at the preSTART handshake below.
        return True

    def before_start(self, child, job):
        self._check()
        need(self._pilot is not None and not self._ready and self._child is None,
             "One synchronous post-assignment preSTART binding")
        identity = self.api.identity(int(child._handle))
        need(identity["pid"] == child.pid and self.api.member(int(child._handle), int(job.handle)),
             "Exact created renderer must be assigned to the current inner Job")
        self._child = dict(identity)
        root = self.descriptor_path.parent
        ready = dict(schema="cat-raw-float-inner-ready/1", nonce=self.descriptor["nonce"],
            descriptor=self.descriptor_pin, controller=self.identity, renderer=identity,
            sourceRef=self.scope["sourceRef"], captureLabel=self.descriptor["captureLabel"],
            innerJobLimitBytes=self._pilot.budget, preSTART=True)
        publish(root / "INNER_READY.json", ready)
        ready_pin = pin(root / "INNER_READY.json")
        deadline = time.perf_counter() + 2.
        while not (root / "OUTER_ADMITTED.json").exists():
            self._check(deep=False)
            need(time.perf_counter() < deadline, "Independent guardian preSTART acknowledgement expired")
            need(self._pilot.watchdog.heartbeat() is None, "Existing supervisor watchdog refused preSTART")
            time.sleep(.025)
        admitted = parsed(read_regular(root / "OUTER_ADMITTED.json", 16384))
        self._check()
        need(admitted["schema"] == "cat-raw-float-outer-admitted/1" and admitted["nonce"] == ready["nonce"]
             and admitted["ready"] == ready_pin and admitted["renderer"] == identity
             and admitted["controller"] == self.identity and admitted["parent"] == self.descriptor["parent"]
             and admitted["fullMembershipRetained"] is True, "Exact retained outer admission required")
        self._ready = True
        self.pulse("preSTART", force=True)

    def completed_prestart_validation(self):
        """One genuine milestone, called only after the first reason() succeeds.

        The caller has just completed its unchanged source/role/host checks.
        Never call this from a timer, wait loop or failed validation. Check the
        old watchdog without resetting it, then authenticate/publish an unexpired
        previous raw pulse, then recheck the OLD watchdog expiry before resetting.
        A partial milestone is fatal to this attempt; it is never retried.
        """
        need(self._pilot is not None and self._pilot.raw_guardian is self and self._ready
             and self._child is not None and not self._pilot._adaptive_started
             and not self._validation_milestone_attempted, "One raw completed-validation milestone before START")
        self._validation_milestone_attempted = True
        root = self._pilot.run
        need(not any((root / name).exists() for name in ('STOP', 'START', 'START.pending')),
             "Stopped or already-started raw validation cannot publish progress")
        watchdog = self._pilot.watchdog
        need(watchdog is not None and watchdog.check() is None,
             "Existing supervisor watchdog refused completed validation")
        previous = self._sequence
        previous_pulse = self._last_pulse
        self.pulse("preSTART", force=True, require_previous_fresh=True)
        completed = time.perf_counter()
        need(type(completed) in (int, float) and math.isfinite(completed)
             and 0 <= completed-previous_pulse <= 2.,
             "Previous raw pulse expired during completed-validation publication")
        need(not any((root / name).exists() for name in ('STOP', 'START', 'START.pending')),
             "Stopped or already-started raw validation cannot complete progress")
        need(watchdog.heartbeat() is None,
             "Existing supervisor watchdog expired during completed-validation publication")
        return dict(schema="cat-raw-prestart-validation-milestone/1", previousSequence=previous,
                    sequence=self._sequence, pulseAt=self._last_pulse, watchdogProgressAt=watchdog.last_progress)

    def _fresh_prestart_pulse(self):
        previous = parsed(read_regular(self.descriptor_path.parent / "INNER_PULSE.json", 4096))
        now = time.perf_counter()
        need(type(now) in (int, float) and math.isfinite(now)
             and type(self._last_pulse) in (int, float) and math.isfinite(self._last_pulse)
             and type(previous.get("sequence")) is int and type(previous.get("measuredAt")) in (int, float)
             and math.isfinite(previous["measuredAt"]) and 0 <= now-self._last_pulse <= 2.,
             "Fresh existing raw preSTART pulse required for completed validation")
        need(previous == dict(schema="cat-raw-float-inner-pulse/1", nonce=self.descriptor["nonce"],
            controller=self.identity, renderer=self._child, sequence=self._sequence,
            measuredAt=self._last_pulse, stage="preSTART"), "Exact owned previous raw preSTART pulse required")
        return now

    def pulse(self, stage, *, force=False, require_previous_fresh=False):
        need(self._ready and self._child is not None and stage in ("preSTART", "supervision"), "Active raw lease pulse")
        need(type(require_previous_fresh) is bool and (not require_previous_fresh
             or (stage == "preSTART" and force is True)), "Exact completed-validation pulse selection")
        now = time.perf_counter()
        if not force and self._last_pulse is not None and now-self._last_pulse < .25:
            return
        need(self._last_pulse is None or now >= self._last_pulse, "Raw lease clock regressed")
        request_path = self.descriptor_path.parent / "GPU_RELEASE_REQUEST.json"
        if request_path.exists() and not self._gpu_request_seen:
            request = parsed(read_regular(request_path, 4096))
            need(request == dict(schema="cat-raw-float-gpu-release/1", nonce=self.descriptor["nonce"],
                controller=self.identity, renderer=self._child, reason="owned-raw-gpu-reserve"),
                "Exact current guardian GPU release request")
            need(stage != "preSTART", "GPU reserve refused before asset START")
            # Existing adaptive release protocol performs the worker cleanup
            # ACK. A direct Supervisor STOP would kill before that ACK.
            self._pilot.request_cooperative_pause("owned-raw-gpu-reserve")
            self._gpu_request_seen = True
        if require_previous_fresh:
            # Read/validate immediately before the existing writer; use this
            # measured time even if publication itself is delayed or fails.
            now = self._fresh_prestart_pulse()
        self._sequence += 1
        replace_owned(self.descriptor_path.parent / "INNER_PULSE.json", dict(schema="cat-raw-float-inner-pulse/1",
            nonce=self.descriptor["nonce"], controller=self.identity, renderer=self._child,
            sequence=self._sequence, measuredAt=now, stage=stage),
            replace_existing=self.api.replace_owned_snapshot)
        self._last_pulse = now

    def finish(self, report):
        self._check()
        need(self._ready and report.get("pid") == self._child["pid"]
             and report.get("ownedJobCloseCompleted") is True and report.get("cleanupErrors") == [],
             "Existing inner owner must finish its unchanged cleanup")
        value=dict(schema="cat-raw-float-inner-owner-finished/1", nonce=self.descriptor["nonce"],
                 controller=self.identity, renderer=self._child,
                 supervision=pin(self._pilot.run / "SUPERVISION.json"), existingInnerCleanupFinished=True)
        authority=getattr(self.safety,"authority",None)
        if authority is not None:value["rawA0Authority"]=authority.retire_receipt()
        publish(self.descriptor_path.parent / "INNER_OWNER_FINISHED.json",value)

    def close(self):
        self.parent.close()
