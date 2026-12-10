"""Finite real raw-owner entry; inert without exact --execute + future HOLD.

Derived ownership from original_phase_controller and qualified retained sleeper
primitives. The parent owns ONE outer Job; normal inner Supervisor owns its ONE
inner Job and keeps close-first finally. No duplicate/inherited Job handle exists.
Only A0 then optionally closed A1, no retry, 24/48 films, no phase/quality credit.
"""
import argparse
import ctypes as C
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import math
import os
from pathlib import Path
import subprocess
import shutil
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
from raw_float_mode import PairController, load_pinned_module, need, parsed, pin, pinned, publish, read_regular

GIB = 2**30
LIMITS = dict(producerJobBytes=6*GIB, producerResidentBytes=4*GIB, outerJobBytes=7*GIB,
    outerProcessBytes=6*GIB, controlPrivateBytes=GIB//4, outerResidentForecastBytes=17*GIB//4,
    outerCommitForecastBytes=7*GIB, liveFloorBytes=4*GIB, burstBytes=GIB//4,
    cpuMask=20480, cpuCount=2, maximumCaptures=2, maximumRetries=0,
    workerSeconds=300, cleanupInsideWorkerSeconds=60, outerSeconds=840,
    preSTARTAckSeconds=2, pulseAgeSeconds=2, gpuIntervalSeconds=1,
    gpuQuerySeconds=1, gpuNoAckSeconds=2, gpuStartupFreeMiB=8192, gpuLiveFreeMiB=2048,
    maximumMembers=32, maximumRetainedIdentities=64, maximumOutputBytes=256*1024**2)
LIMITS.update(maximumOutputEntries=512, maximumAllocatedOutputUpperBoundBytes=GIB)
OUTER_ENVELOPE = dict(schema="cat-raw-float-outer-owner-envelope/1", limits=LIMITS,
    scope="One finite independent parent Job around the unchanged six-GiB producer role")


# GPU reader extracted verbatim from the preserved original phase controller.
# Provenance and exact function hashes are in the materialization manifest.
def gpu_sample(timeout=3):
    result=subprocess.run([str(Path(os.environ['SystemRoot'])/'System32/nvidia-smi.exe'),
        '--query-gpu=name,memory.total,memory.free,utilization.gpu','--format=csv,noheader,nounits'],
        capture_output=True,text=True,timeout=timeout,
        creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    need(result.returncode==0 and len(result.stdout)<4096 and len(result.stderr)<4096,'Bounded GPU preflight failed')
    rows=[row.split(',') for row in result.stdout.splitlines() if row.strip()]
    need(len(rows)==1 and len(rows[0])==4,'One expected GPU required')
    name,total,free,util=[v.strip() for v in rows[0]]
    need(name=='NVIDIA GeForce RTX 3080 Ti' and 0<=int(free)<=int(total) and 0<=int(util)<=100,
        'Unsupported or incoherent GPU sample: '+repr(rows))
    return dict(name=name,totalMiB=int(total),freeMiB=int(free),utilizationPercent=int(util))

def sources(scope, safety):
    hold = safety.require_released_hold()
    need(scope["schema"] == "cat-raw-float-owned-entry-scope/1" and scope["limits"] == LIMITS
         and hold.get("rawFloatOuterEnvelope") == OUTER_ENVELOPE
         and scope["owner"] == hold.get("rawFloatOwner") and hold.get("rawFloatWitness") == scope["rawAuthority"]
         and scope["sourceRef"] == hold.get("authoritySource") == hold.get("runtimeSourceRef") == hold.get("actorSourceRef")
         and scope["owner"]["entry"] == pin(__file__), "Exact separately released raw owner scope")
    need(set(scope["owner"]) == {"entry","lease","supervisor","ownedNative"},
         "Exact pinned retained owner source domain")
    need(hold.get("originalFacingGroups") is True and hold.get("actionReadback") is True
         and hold.get("residentWindow")==dict(action="lance_walk",maxPhases=1)
         and hold.get("cyclesConcurrentStatesFactor")=="0.25"
         and os.environ.get("CYCLES_CONCURRENT_STATES_FACTOR")=="0.25",
         "Exact original one-phase/readback and bounded native Cycles scheduling")
    need(type(scope["captures"]) is int and 1 <= scope["captures"] <= 2
         and type(scope["sourcePins"]) is list and 1 <= len(scope["sourcePins"]) <= 256,
         "Finite source/capture domain")
    total = 0
    for row in scope["sourcePins"]:
        total += row["bytes"]
        need(total <= 64*1024**2, "Bounded source bookend domain; no full asset-tree hashing")
        pinned(row, 16*1024**2)
    for row in scope["owner"].values():
        pinned(row, 256*1024)
    return hold


class RetainedOuterMembers:
    """Actual complete bounded Job census, with process-only retained proofs.

    No image-name filter or guessed process tree is used. Every reported member
    must have exact creation identity and exact membership in the anonymously
    created Job whose sole handle stays here. At most 32 current members and
    64 retained process handles remain supported. Only when that handle budget
    is needed, positively terminal exact members absent from the fresh census
    may be closed and archived as immutable values. The archive is separately
    bounded; no missing PID, guessed tree or archived identity grants ownership.
    Churn still refuses success; normal closure requires a fresh empty Job list.
    """
    class _CensusInstability(RuntimeError):
        """A verified incomplete list; never membership or terminal evidence."""
        def __init__(self, stage, snapshot):
            self.stage, self.snapshot = stage, snapshot
            super().__init__("Verified incomplete outer Job census: " + stage)

    HISTORY_RECORD_LIMIT = 1024
    HISTORY_RECORD_BYTES = 64 * 1024
    CENSUS_REOBSERVE_SECONDS = .01

    def __init__(self, native, api, job, watchdog):
        self.native, self.api, self.job = native, api, job
        self.proofs = {}
        # Append-only immutable (PID, creation FILETIME, exit code) values. Each
        # entry is admitted only after exact ownership, terminal poll and checked
        # handle closure. It never retains a process object or handle.
        self._retired = []
        self._retired_keys = set()
        self._retired_bytes = 2  # Compact JSON array's opening/closing brackets.
        self.last = ()
        self.closed = False
        self.watchdog = watchdog
        self.terminal_after_close = None
        self.first_incomplete_census = None
        self.incomplete_census_count = 0
        self._census_reobserve_pending = False
        self.first_failed_census = None
        self.first_failed_census_attempted = False
        self.first_failed_census_capture_failed = False
        self.open_failure_count = 0
        self.first_open_failure = self.last_open_failure = None

    def capture(self):
        for attempt in range(3):
            if attempt:
                # Consecutive back-to-back queries can sample the same transient
                # process exit. Leave a short gap only after discarding the
                # prior observation. The attempt count and deadline stay fixed.
                time.sleep(self.CENSUS_REOBSERVE_SECONDS)
            need(self.watchdog.heartbeat() is None, "Independent outer progress watchdog")
            try:
                value = self._capture_once()
            except self._CensusInstability as error:
                # Discard the whole observation without opening, closing or
                # forgetting any proof. This consumes an existing attempt.
                self._census_reobserve_pending = True
                if error.stage == "unopened-member-bookend":
                    self.last_open_failure["freshSnapshot"] = deepcopy(error.snapshot)
                    self.last_open_failure["retryWholeCapture"] = True
                continue
            if value is not None:
                return value
        raise RuntimeError("Complete outer membership did not stabilize within three bounded observations")

    def _retryable_incomplete_snapshot(self, row):
        """Recognize only a bounded successful native ABI list marked incomplete.

        Windows defines count < assigned as incomplete, even when the call
        succeeds. No PID from this row is admitted. Malformed, failed, slow,
        oversized or differently bound queries retain their ordinary refusal.
        ReturnLength may exceed the valid PID extent; padding is not a PID.
        """
        try:
            maximum = LIMITS["maximumMembers"]
            pointer = C.sizeof(C.c_size_t)
            assigned, count = row["assigned"], row["count"]
            size = 8 + maximum * pointer
            if not (type(row) is dict and row["querySucceeded"] is True
                    and type(row["win32Error"]) is int and row["win32Error"] == 0
                    and type(row["querySeconds"]) in (int, float) and 0 <= row["querySeconds"] <= .5
                    and type(self.job.handle) is int and self.job.handle > 0
                    and self.job.record.get("closeAttempted") is False
                    and type(row["queriedJobHandle"]) is int and row["queriedJobHandle"] == self.job.handle
                    and type(row["infoClass"]) is int and row["infoClass"] == 3
                    and type(row["sizeofDWORD"]) is int and row["sizeofDWORD"] == 4
                    and type(row["sizeofULONG_PTR"]) is int and row["sizeofULONG_PTR"] == pointer
                    and type(row["bufferBytes"]) is int and row["bufferBytes"] == size
                    and type(assigned) is int and type(count) is int and 0 <= count < assigned <= maximum
                    and row["decodedTruncated"] is False
                    and type(row["returnedLength"]) is int and 8 + count * pointer <= row["returnedLength"] <= size
                    and type(row["decodedPids"]) is list and len(row["decodedPids"]) == count
                    and all(type(pid) is int and 0 < pid <= 0xffffffff for pid in row["decodedPids"])
                    and len(set(row["decodedPids"])) == count
                    and type(row["rawBufferHex"]) is str and len(row["rawBufferHex"]) == 2 * size):
                return False
            raw = bytes.fromhex(row["rawBufferHex"])
            return (len(raw) == size and int.from_bytes(raw[:4], "little") == assigned
                and int.from_bytes(raw[4:8], "little") == count
                and [int.from_bytes(raw[8+i*pointer:8+(i+1)*pointer], "little")
                     for i in range(count)] == row["decodedPids"])
        except (KeyError, TypeError, ValueError, OverflowError):
            return False  # Allocation failure is not a retryable census.

    def _census(self, stage, require_empty=False):
        # One fixed query; capture alone owns the existing three-attempt budget.
        # Final-empty runs after proof handles close and remains strict/fatal.
        # First incomplete and first fatal evidence are separate and bounded.
        snapshot = None
        try:
            snapshot = self.job.members_snapshot(capacity=LIMITS["maximumMembers"])
            need(snapshot["querySeconds"] <= .5, "Slow outer Job census")
            if (not require_empty and stage in ("before-members", "after-members", "unopened-member-bookend")
                    and self._retryable_incomplete_snapshot(snapshot)):
                # Allocate the evidence before signalling instability. If that
                # fails, the ordinary fatal path preserves refusal; no retry.
                if self.first_incomplete_census is None:
                    self.first_incomplete_census = dict(stage=stage, maximumMembers=LIMITS["maximumMembers"],
                        snapshot=deepcopy(snapshot), reason="Successful native list is incomplete", admissionCredit=False)
                self.incomplete_census_count += 1
                raise self._CensusInstability(stage, snapshot)
            pids = tuple(self.job.members_from_snapshot(snapshot, maximum=LIMITS["maximumMembers"]))
            need(len(pids) <= LIMITS["maximumMembers"] and len(pids) == len(set(pids)),
                 "Complete unique outer Job set")
            need(not require_empty or not pids, "Actual outer Job is not empty after retained identities retired")
            return snapshot, pids
        except self._CensusInstability:
            raise
        except BaseException as error:
            if not self.first_failed_census_attempted:
                self.first_failed_census_attempted = True
                try:
                    self.first_failed_census = dict(stage=stage, maximumMembers=LIMITS["maximumMembers"],
                        snapshot=deepcopy(snapshot), reason=repr(error)[:1024], admissionCredit=False)
                except BaseException:
                    # Evidence allocation cannot replace the original refusal.
                    # Never relabel a later snapshot as the first failed query.
                    self.first_failed_census_capture_failed = True
            raise

    def _capture_once(self):
        before, pids = self._census("before-members")
        if self._census_reobserve_pending:
            # A discarded after-list may have interrupted a prior complete
            # binding. Absence in the new complete set cannot erase a held live
            # identity: require its actual terminal poll before proceeding.
            for key, proof in self.proofs.items():
                if key[0] in pids:
                    continue
                expected = dict(pid=key[0], creationFileTime=key[1])
                need(proof.handle is not None and proof.identity == expected
                     and proof.record.get("exactOuterMember") is True
                     and self.api.identity(proof.handle) == expected,
                     "Disappeared member lacks exact retained exit proof")
                code = proof.poll()
                need(type(code) is int and 0 <= code <= 0xffffffff
                     and proof.record.get("signaled") is True
                     and proof.record.get("identityExact") is True
                     and proof.record.get("exitCode") == code,
                     "Disappeared member lacks exact retained exit proof")
            self._census_reobserve_pending = False
        current = []
        for pid in pids:
            need(self.watchdog.heartbeat() is None, "Outer census progress watchdog")
            matches = [p for key, p in self.proofs.items() if key[0] == pid and p.handle is not None]
            need(len(matches) <= 1, "Ambiguous retained PID identity")
            if matches:
                proof = matches[0]
                need(self.api.identity(proof.handle) == proof.identity, "Retained Job member identity changed")
            else:
                if len(self.proofs) >= LIMITS["maximumRetainedIdentities"]:
                    self._retire_absent(pids)
                need(len(self.proofs) < LIMITS["maximumRetainedIdentities"], "Retained identity limit")
                C.set_last_error(0)
                handle = self.api.api.OpenProcess(0x100000 | 0x1000, False, pid)
                error = C.get_last_error()  # Preserve the actual OpenProcess boundary.
                if not handle:
                    failure = dict(pid=pid, win32Error=error, beforeSnapshot=deepcopy(before),
                        freshSnapshot=None, retryWholeCapture=False, identityOrTerminalCredit=False)
                    self.open_failure_count += 1
                    self.last_open_failure = failure
                    if self.first_open_failure is None:
                        self.first_open_failure = failure
                    if error == 87:  # ERROR_INVALID_PARAMETER; absence alone never excuses access/errors.
                        fresh, current_pids = self._census("unopened-member-bookend")
                        failure["freshSnapshot"] = deepcopy(fresh)
                        if pid not in current_pids:
                            for missing in set(pids)-set(current_pids):
                                held = [p for p in self.proofs.values() if p.identity["pid"] == missing]
                                # Only an actually retained identity can require
                                # a positive exit. Other never-bound observations
                                # are discarded, never owned/retired by absence.
                                need(not held or any(p.record.get("exactOuterMember") is True
                                         and p.poll() is not None for p in held),
                                     "Disappeared member lacks exact retained exit proof")
                            # An unbound PID has no retained identity or exit proof.
                            # Discard this entire observation; a new complete set
                            # must bind independently within capture's existing limit.
                            failure["retryWholeCapture"] = True
                            return None
                    need(False, "Open only a reported outer Job member: pid="+str(pid)+" win32="+str(error))
                proof = self.native.RetainedProcess(self.api, handle, None, {})
                try:
                    proof.identity = self.api.identity(handle)
                    proof.record["identity"] = dict(proof.identity)
                    need(proof.identity["pid"] == pid, "Opened member PID differs")
                    key = pid, proof.identity["creationFileTime"]
                    need(key not in self.proofs and key not in self._retired_keys, "Duplicate or resurrected retained identity")
                    self.proofs[key] = proof
                except BaseException:
                    proof.close()
                    raise
            member = self.api.member(proof.handle, self.job.handle)
            need(member or (proof.record.get("exactOuterMember") is True and proof.poll() is not None),
                 "Member escaped exact outer Job without positive retained exit proof")
            if member: proof.record["exactOuterMember"] = True
            current.append(proof)
        after, final = self._census("after-members")
        if final != pids:
            for pid in set(pids)-set(final):
                need(any(p.identity["pid"] == pid and p.record.get("exactOuterMember") is True
                         and p.poll() is not None for p in self.proofs.values()),
                     "Disappeared member lacks exact retained exit proof")
            return None  # New complete set is rebound, never a guessed subset.
        self.last = pids
        return tuple(current)

    def _retire_absent(self, current_pids):
        """Free quota only for checked terminal handles outside this census.

        Existing returned/current proof handles stay valid for caller sampling.
        Overflow is checked before close. A close/history failure is fatal and
        never removes the proof from the held map or silently retries a close.
        """
        need(self.job.handle is not None and self.job.record.get("closeAttempted") is False,
             "Do not retire against a closed or closing Job")
        current = set(current_pids)
        for key, proof in tuple(self.proofs.items()):
            if key[0] in current:
                continue
            expected = dict(pid=key[0], creationFileTime=key[1])
            need(proof.handle is not None and proof.identity == expected
                 and proof.record.get("exactOuterMember") is True,
                 "Only previously exact held members may retire")
            need(self.api.identity(proof.handle) == expected,
                 "Retained identity changed before early retirement")
            code = proof.poll()  # Actual signaled wait + exit + identity checks.
            if code is None:
                continue
            need(type(code) is int and 0 <= code <= 0xffffffff
                 and type(key[0]) is int and 0 < key[0] <= 0xffffffff
                 and type(key[1]) is int and 0 < key[1] <= 0xffffffffffffffff
                 and proof.record.get("signaled") is True
                 and proof.record.get("identityExact") is True
                 and proof.record.get("exitCode") == code,
                 "Exact positive terminal proof required before early close")
            record = key[0], key[1], code
            # Exact byte extent for [[pid,creationFileTime,exitCode],...]. All
            # values are bounded nonnegative integers; no escaping is possible.
            extent = 4 + sum(len(str(value)) for value in record)
            new_size = self._retired_bytes + extent + int(bool(self._retired))
            need(key not in self._retired_keys
                 and len(self._retired) < self.HISTORY_RECORD_LIMIT
                 and new_size <= self.HISTORY_RECORD_BYTES,
                 "Bounded terminal history exhausted before handle close")
            proof.close()
            need(proof.handle is None and proof.record.get("processCloseAttempted") is True
                 and proof.record.get("processHandleClosed") is True,
                 "Checked terminal proof handle close required")
            # The watchdog can close the Job concurrently. Its actual close
            # flag is set before native CloseHandle; success here establishes
            # terminal proof AND process-handle close before any Job-close attempt.
            need(self.job.handle is not None and self.job.record.get("closeAttempted") is False,
                 "Terminal retirement raced original Job close; no before-close credit")
            self._retired.append(record)
            self._retired_keys.add(key)
            self._retired_bytes = new_size
            del self.proofs[key]  # Only after close AND immutable evidence retained.

    def _retired_record(self):
        """Value-only proof collected before Job close; never a post-close wait."""
        return dict(schema="cat-raw-retired-terminal-history/1",
            recordFields=["pid", "creationFileTime", "exitCode"],
            records=list(self._retired), count=len(self._retired),
            compactRecordBytes=self._retired_bytes,
            maximumRecords=self.HISTORY_RECORD_LIMIT,
            maximumCompactRecordBytes=self.HISTORY_RECORD_BYTES,
            exactPriorMembership=True, positiveTerminalIdentityAndExit=True,
            checkedProofHandlesClosed=True, observedBeforeOriginalJobClose=True)

    def held_conflict_snapshot(self):
        """Freeze already-held proof references before a host PID/name snapshot.

        This is not PID history: no process handle is opened or duplicated. Only
        exact, previously owned handles still held by this owner are eligible.
        A later census may retire them normally; that makes the saved reference
        ineligible rather than granting archive-based ownership or quota credit.
        """
        need(not self.closed and len(self.proofs) <= LIMITS["maximumRetainedIdentities"],
             "Bounded open retained conflict roster")
        held = {}
        for key, proof in self.proofs.items():
            if (proof.handle is None or proof.record.get("processCloseAttempted") is not False
                    or proof.record.get("exactOuterMember") is not True):
                continue
            expected = dict(pid=key[0], creationFileTime=key[1])
            need(proof.identity == expected and key[0] not in held,
                 "Unique exact already-held conflict identity")
            held[key[0]] = (proof, proof.handle, expected)
        return held

    def held_terminal_conflict(self, held, pid):
        """Prove a stale snapshot row belongs to an exact still-held exit.

        The snapshot must precede host enumeration, and this same proof object
        and original process handle must remain held through the refreshed Job
        census and checks below. Windows keeps its PID unique while that handle
        remains open. Retired/closed handles and value-only history never qualify.
        No PID is reopened, no Job membership is guessed after exit, and no wait
        or retry is added. This proves ownership, not successful capture output.
        """
        saved = held.get(pid)
        if saved is None:
            return None
        proof, handle, expected = saved
        key = expected["pid"], expected["creationFileTime"]
        def still_held():
            return (self.proofs.get(key) is proof and proof.handle == handle
                and handle is not None and proof.identity == expected
                and proof.record.get("processCloseAttempted") is False
                and proof.record.get("exactOuterMember") is True)
        if not still_held():
            return None
        before = self.api.identity(handle)
        code = proof.poll()  # Actual signaled wait, exit code and handle identity.
        after = self.api.identity(handle)
        need(still_held() and before == after == expected,
             "Original terminal conflict handle identity must remain exact")
        if code is None:
            return None
        need(type(code) is int and 0 <= code <= 0xffffffff
             and proof.record.get("signaled") is True
             and proof.record.get("identityExact") is True
             and proof.record.get("exitCode") == code,
             "Positive exact held-terminal conflict proof")
        return dict(identity=dict(expected), identityBefore=before, identityAfter=after,
            priorExactOuterMember=True, originalHandleStillHeld=True,
            heldBeforeHostSnapshot=True, signaled=True, exitCode=code)

    def contains(self, identity):
        return any(p.identity == identity and p.identity["pid"] in self.last
                   and p.poll() is None for p in self.proofs.values())

    def finish(self, controller):
        """Retain through signaled identity proof, close proofs, then query empty.

        Process proof handles are never a second Job handle. Failed close/exit/
        empty census refuses the pair, even if ordinary worker output exists.
        """
        self.capture()
        deadline = time.perf_counter()+2.
        exits = []
        errors = []
        for proof in self.proofs.values():
            try:
                while proof.poll() is None:
                    need(self.watchdog.heartbeat() is None and time.perf_counter() < deadline,
                         "Finite independent retained-member wait")
                    time.sleep(.025)
                code = proof.poll()
                exits.append(dict(identity=dict(proof.identity), exitCode=code, signaled=True, identityExact=True))
            except BaseException as error: errors.append(repr(error))
        # The created controller handle is independent from census proof handles.
        try:
            need(controller.poll() is not None, "Created controller must signal")
            controller.close()
        except BaseException as error: errors.append(repr(error))
        for proof in self.proofs.values():
            try: proof.close()
            except BaseException as error: errors.append(repr(error))
        self.closed = not errors
        need(not errors, "Retained member retirement refused: " + repr(errors))
        snapshot, _ = self._census("final-empty", require_empty=True)
        return dict(schema="cat-raw-retained-normal-close/2",
                    processHandleSignalled=True, jobMembersAbsent=True,
                    exactMemberExits=exits, exactMemberExitsScope="remaining-held-roster",
                    retiredBeforeJobClose=self._retired_record(),
                    observedIdentityCount=len(self._retired)+len(exits),
                    emptyJobSnapshot=snapshot, proofHandlesClosed=True)

    def close(self):
        errors = []
        deadline = time.perf_counter()+1.5
        for proof in self.proofs.values():
            if proof.handle is not None:
                if self.terminal_after_close is None and proof.record.get("exactOuterMember") is True:
                    try: proof.wait(max(0,int((deadline-time.perf_counter())*1000)))
                    except BaseException as error: errors.append("Retained member exit: "+repr(error))
                try: proof.close()
                except BaseException as error: errors.append(repr(error))
        self.closed = not errors
        need(not errors, "Member proof close errors: " + repr(errors))

    def wait_after_original_close(self, milliseconds=1500):
        """Complete terminal evidence with explicitly separate observation phases.

        Retired history proves terminal identity/exit and checked handle closure
        BEFORE original Job close. Only the remaining held roster is waited AFTER
        it. /2 does not reinterpret archived facts as post-close native queries.

        Cancellation must close the sole original Job first. No Job query is
        legal here: its handle is gone. A single shared deadline bounds the
        complete roster; later members receive only the remaining time. The
        result proves the held roster signaled, not a new post-close census.
        Proof handles remain owned until independent close attempts in finally.
        """
        need(type(milliseconds) is int and 0 < milliseconds <= 1500,
             "One bounded retained-roster retirement deadline")
        need(self.job.handle is None and self.job.record.get("closeSucceeded") is True,
             "Close sole original Job before retained terminal waits")
        need(self.terminal_after_close is None and (self.proofs or self._retired),
             "One terminal proof for a nonempty held or retired roster")
        frozen = tuple(sorted(self.proofs.items()))
        deadline = time.perf_counter()+milliseconds/1000.
        rows = []
        for key, proof in frozen:
            expected = dict(pid=key[0], creationFileTime=key[1])
            row = dict(expectedIdentity=expected, complete=False)
            try:
                need(proof.record.get("exactOuterMember") is True and proof.handle is not None
                     and proof.identity == expected, "Exact retained membership/identity proof required")
                row["identityBeforeWait"] = self.api.identity(proof.handle)
                need(row["identityBeforeWait"] == expected, "Retained identity changed before terminal wait")
                remaining = max(0, int((deadline-time.perf_counter())*1000))
                row["waitBudgetMilliseconds"] = remaining
                row["exitCode"] = proof.wait(remaining)
                row["identityAfterWait"] = self.api.identity(proof.handle)
                need(row["identityAfterWait"] == expected and type(row["exitCode"]) is int
                     and proof.record.get("signaled") is True and proof.record.get("identityExact") is True,
                     "Positive retained PID/creation/exit proof required")
                row.update(waitReturned=True, signaled=True, identityExact=True, complete=True)
            except BaseException as error:
                row["error"] = repr(error)
            rows.append(row)
        within_deadline = time.perf_counter() <= deadline
        result = dict(schema="cat-raw-retained-terminal-after-close/2",
            originalJobClosed=True, closedJobQueried=False, sharedDeadlineMilliseconds=milliseconds,
            frozenRoster=[dict(pid=key[0], creationFileTime=key[1]) for key, _ in frozen],
            retainedCount=len(frozen), terminalMembers=rows,
            retainedCountScope="remaining-held-roster",
            retiredBeforeJobClose=self._retired_record(),
            observedIdentityCount=len(self._retired)+len(frozen),
            withinSharedDeadline=within_deadline,
            complete=within_deadline and len(rows)==len(frozen) and all(row["complete"] for row in rows))
        self.terminal_after_close = result
        return result


def fresh_host(api, *, admission=False, owned=()):
    sample = api.sample(owned)
    need(sample["osProcessCount"] >= 100, "Full-host native counter scope required")
    floor = LIMITS["liveFloorBytes"]
    need(min(sample["availablePhysical"], sample["processAvailableCommit"], sample["systemAvailableCommit"]) >= floor,
         "Independent outer host live floor")
    if admission:
        need(sample["availablePhysical"] >= floor+LIMITS["outerResidentForecastBytes"]+LIMITS["burstBytes"]
             and min(sample["processAvailableCommit"], sample["systemAvailableCommit"])
             >= floor+LIMITS["outerCommitForecastBytes"]+LIMITS["burstBytes"],
             "Full outer7GiB/4.25GiB admission, no resident credit")
    return sample


def root_host_preflight(record):
    """Same explicit full-host proof contract used by the qualified tiny owner.

    Proves the parent's initial launch namespace/absence; current same-parent
    native memory/conflict samples remain mandatory throughout both captures.
    """
    proof=parsed(pinned(record,16384))
    observed=datetime.fromisoformat(proof["observedUtc"].replace("Z","+00:00"))
    need(proof.get("schema")=="live-stress-full-host-preflight/1" and proof.get("scope")=="full-host"
         and proof.get("collection")=="require_escalated-read-only" and proof.get("gameProcesses")==[]
         and proof.get("conflictingActors")==[] and type(proof.get("processCount")) is int
         and proof["processCount"]>=100 and observed.tzinfo is not None
         and 0 <= (datetime.now(timezone.utc)-observed).total_seconds() <= 60,
         "Fresh independent Root full-host launch proof required")


def output_budget(scope, run_root):
    """Only three fresh owned output trees, never original assets or art inputs.

    The 1MiB-per-entry rounding is deliberately conservative on both C: and D:;
    it is an upper bound, not a report of measured NTFS allocation or ownership.
    No full-tree hash/copy occurs. Fail before unbounded enumeration is possible.
    """
    roots = [Path(run_root),Path(scope["paths"]["bank"]),Path(scope["paths"]["scratch"])]
    entries=logical=allocated_upper=0
    for root in roots:
        root=root.resolve()
        existing=root
        while not existing.exists():existing=existing.parent
        reserve=(200 if existing.drive.upper()=="C:" else 20)*GIB
        need(shutil.disk_usage(existing).free >= reserve+GIB, "Owned output volume working reserve")
        pending=[root] if root.exists() else []
        while pending:
            parent=pending.pop()
            with os.scandir(parent) as scan:
                for row in scan:
                    entries+=1
                    need(entries<=512,"Bounded owned-output entry count")
                    info=row.stat(follow_symlinks=False)
                    need(not row.is_symlink() and not getattr(info,"st_file_attributes",0)&0x400,
                         "Owned output acquired a reparse entry")
                    if row.is_dir(follow_symlinks=False):
                        pending.append(Path(row.path));allocated_upper+=2**20
                    else:
                        logical+=info.st_size
                        allocated_upper+=max(1,(info.st_size+2**20-1)//2**20)*2**20
                    need(logical<=256*1024**2 and allocated_upper<=GIB,"Owned raw output bound")
    return dict(entries=entries,logicalBytes=logical,allocated1MiBUpperBound=allocated_upper)


def inner_acknowledgement(root, nonce, controller, renderer,authority_pin=None):
    value = parsed(read_regular(root / "INNER_OWNER_FINISHED.json", 16384))
    need(value["schema"] == "cat-raw-float-inner-owner-finished/1" and value["nonce"] == nonce
         and value["controller"] == controller and value["renderer"] == renderer
         and value["existingInnerCleanupFinished"] is True,
         "Exact current inner cleanup acknowledgement required")
    report = parsed(pinned(value["supervision"]))
    need(Path(value["supervision"]["path"]) == root/"supervisor/SUPERVISION.json"
         and report["pid"] == renderer["pid"] and report["ownedJobCloseCompleted"] is True
         and report["cleanupErrors"] == [], "Actual current inner owner cleanup proof required")
    if authority_pin is not None:
        receipt=value["rawA0Authority"]
        need(receipt["complete"] is True and receipt["proofHandleClosed"] is True
             and receipt["authority"]==authority_pin and receipt["role"]=="controller"
             and receipt["process"]==controller and receipt["consumed"]==["inner-job","START"],
             "Current typed controller authority acknowledgement required")
        pinned(receipt["claim"],16384)
    return value


class GuardianPulse:
    """Bounded same-host perf_counter pulse lease; failures stop the owner.

    observe receives the caller's earlier loop tick as a monotonic lower bound.
    Pulse bytes are read/parsed once before sampling the comparison clock. The
    writer uses the same host perf_counter domain. New sequence alone refreshes
    progress; a new clock sample grants no sequence/progress credit by itself.
    last_observation retains only bounded scalars for the existing failure file.
    """
    @staticmethod
    def _finite_clock(value):
        try:
            return type(value) in (int, float) and math.isfinite(value)
        except OverflowError:
            return False

    def __init__(self, root, nonce, controller, renderer, now, *, snapshot_reader=None):
        need(self._finite_clock(now), "Finite independent owner clock required")
        self.root, self.nonce, self.controller, self.renderer = Path(root), nonce, controller, renderer
        self.sequence, self.last_progress, self.last_now = 0, now, now
        self.last_observation = None
        need(snapshot_reader is None or callable(snapshot_reader), "Explicit trusted pulse snapshot reader")
        self._read_snapshot = snapshot_reader

    def observe(self, now):
        observation = dict(schema="cat-raw-guardian-pulse-observation/1", check="loop-clock",
            loopAt=None, observedAt=None, previousObservedAt=self.last_now,
            previousProgressAt=self.last_progress, expectedSequence=self.sequence,
            pulsePresent=None, pulseSequence=None, pulseMeasuredAt=None, pulseAge=None,
            progressAge=None, nonceMatches=None, controllerMatches=None, rendererMatches=None)
        self.last_observation = observation
        need(self._finite_clock(now), "Independent owner clock regressed")
        observation["loopAt"] = now
        need(now >= self.last_now, "Independent owner clock regressed")
        path = self.root / "INNER_PULSE.json"
        observation["check"] = "read-pulse"
        observation["pulsePresent"] = path.exists()
        reader = read_regular if self._read_snapshot is None else self._read_snapshot
        pulse = parsed(reader(path, 4096)) if observation["pulsePresent"] else None
        # No finally clock query: a read/parse error remains the original error.
        observation["check"] = "post-read-clock"
        observed = time.perf_counter()
        need(self._finite_clock(observed), "Independent owner clock regressed")
        observation["observedAt"] = observed
        need(observed >= now and observed >= self.last_now, "Independent owner clock regressed")
        self.last_now = observed
        if observation["pulsePresent"]:
            observation["check"] = "pulse-fields"
            need(type(pulse) is dict, "Fresh exact independent Supervisor pulse")
            measured, sequence = pulse.get("measuredAt"), pulse.get("sequence")
            observation.update(nonceMatches=pulse.get("nonce") == self.nonce,
                controllerMatches=pulse.get("controller") == self.controller,
                rendererMatches=pulse.get("renderer") == self.renderer,
                pulseSequence=sequence if type(sequence) is int else None,
                pulseMeasuredAt=measured if self._finite_clock(measured) else None)
            need(observation["nonceMatches"] and observation["controllerMatches"]
                 and observation["rendererMatches"] and type(sequence) is int
                 and sequence >= self.sequence and self._finite_clock(measured),
                 "Fresh exact independent Supervisor pulse")
            observation["check"] = "pulse-age"
            age = observed-measured
            observation["pulseAge"] = age if self._finite_clock(age) else None
            need(self._finite_clock(age) and 0 <= age <= 2., "Fresh exact independent Supervisor pulse")
            if sequence > self.sequence:
                self.sequence, self.last_progress = sequence, observed
        observation["check"] = "progress-age"
        age = observed-self.last_progress
        observation["progressAge"] = age if self._finite_clock(age) else None
        need(self._finite_clock(age) and age <= 2., "Inner native/control path stopped making progress")
        observation["check"] = "accepted"


def inner(args, scope, safety, check):
    from action_pilot import FiniteBankCapability, ResidentWindow
    from raw_float_owner_lease import RawGuardianLease
    from supervise import PilotSupervisor
    need(Path(PilotSupervisor.__init__.__code__.co_filename).resolve()
         == Path(scope["owner"]["supervisor"]["path"]).resolve(), "Actual pinned Supervisor owner extension")
    check()
    descriptor = Path(args.descriptor).resolve()
    deadline = time.perf_counter()+2.
    while not descriptor.exists():
        need(time.perf_counter() < deadline, "Actual guardian descriptor expired")
        time.sleep(.025)
    value = parsed(read_regular(descriptor, 16384))
    lease = RawGuardianLease(descriptor, safety=safety, scope=scope, source_check=check)
    authority=getattr(safety,"authority",None)
    try:
        attempt = descriptor.parent
        paths = dict(scope["paths"])
        paths["bank"] = str(Path(paths["bank"]) / value["captureLabel"])
        paths["scratch"] = str(Path(paths["scratch"]) / value["captureLabel"])
        paths["out"] = str(attempt / "supervisor/worker")
        cap = FiniteBankCapability(attempt / "supervisor", **paths, source_ref=scope["sourceRef"],
            action="lance_walk", max_phases=1, action_readback=True, cooperative_memory=True,
            resident_window=ResidentWindow("lance_walk", 1), original_facing_groups=True,
            raw_float_witness_spec=Path(value["spec"]["path"]),raw_a0_authority=authority)
        pilot = PilotSupervisor(attempt / "supervisor", Path(scope["rawAuthority"]["worker"]["path"]), cap.args,
            job_gib=6, resident_gib=4, timeout=300, blender_threads=2, cycles_allocation_log=True,
            bank_capability=cap, adaptive_memory=True, raw_guardian=lease,raw_a0_authority=authority)
        report = pilot.run_pilot()
        lease.finish(report)
        need(report["exitCode"] == 0 and report["cleanupErrors"] == [] and not report["reason"]
             and not report["error"], "Existing renderer Supervisor refused diagnostic completion")
    finally:
        try:lease.close()
        finally:
            if authority is not None:authority.close()


def observe_host_conflicts(windows, legacy, members, observation=None):
    """Classify conflict names using exact live or continuously held exit proof.

    Already-held proof references are frozen before the full-host PID snapshot,
    then the Job census is refreshed as before. The ordinary live exemption is
    unchanged. An absent candidate can additionally qualify only through its
    same, still-held, previously exact-owned handle and positive terminal proof.
    Its PID cannot have been recycled while that handle stayed open. Closed or
    retired history, foreign/unknown candidates and unreadable proofs still
    refuse. No process is reopened, no extra host query, wait or retry is added.
    This is bounded diagnostic data only; no files are written here.
    """
    held_before_snapshot = members.held_conflict_snapshot()
    began = time.perf_counter()
    candidates = legacy.conflicts(windows.processes(), None)
    snapshot_finished = time.perf_counter()
    if not candidates:
        return None
    rows = [dict(pid=pid, name=name[:260], identity=None, identityExact=False,
        live=None, exactOuterMember=None, exempted=False, classification="census-unavailable")
        for pid, name in candidates[:16]]
    report = observation if observation is not None else {}
    report.update(schema="cat-raw-host-conflict-observation/1",
        processSnapshotStartedAt=began, processSnapshotFinishedAt=snapshot_finished,
        membershipFinishedAt=None, candidateCount=len(candidates), reportedCount=len(rows),
        truncatedCount=len(candidates)-len(rows), refusedCount=len(candidates),
        candidates=rows, retainedIdentities=[])
    try:
        current = members.capture()
    except Exception as error:
        report["censusError"] = repr(error)[:500]
        raise  # Preserve the actual census failure, with its snapshot evidence.
    report["membershipFinishedAt"] = time.perf_counter()
    report["retainedIdentities"] = [dict(proof.identity) for proof in current]
    by_pid = {proof.identity["pid"]: proof for proof in current}
    exempted = 0
    # A complete retained set has at most eight members. More than sixteen
    # conflicting names necessarily includes an unexempted candidate; bound the
    # diagnostics without dropping the refusal for any unreported remainder.
    for row in rows:
        pid = row["pid"]
        row["classification"] = "outside-retained-set"
        proof = by_pid.get(pid)
        if proof is not None:
            row["identity"] = dict(proof.identity)
            try:
                before = members.api.identity(proof.handle)
                membership = members.api.member_snapshot(proof.handle, members.job.handle)
                row["membership"] = membership
                row["live"] = proof.poll() is None
                after = members.api.identity(proof.handle)
                row["identityExact"] = before == after == proof.identity
                row["exactOuterMember"] = (membership["querySucceeded"] is True
                    and membership["inJob"] is True)
                row["exempted"] = (row["identityExact"] and row["live"]
                    and row["exactOuterMember"])
                row["classification"] = "exact-live-owned" if row["exempted"] else "unverified-retained"
            except Exception as error:
                row["classification"] = "ownership-query-failed"
                row["error"] = repr(error)[:500]
        else:
            try:
                terminal = members.held_terminal_conflict(held_before_snapshot, pid)
                if terminal is not None:
                    row.update(identity=dict(terminal["identity"]), identityExact=True,
                        live=False, exempted=True, classification="exact-held-terminal-owned",
                        terminalProof=terminal)
            except Exception as error:
                row["classification"] = "ownership-query-failed"
                row["error"] = repr(error)[:500]
        exempted += int(row["exempted"])
    report["refusedCount"] = len(candidates)-exempted
    return report


def capture(index, *, args, scope, safety, native, api, check, pair, previous):
    label = ("A0", "A1")[index]
    authority=getattr(safety,"authority",None)
    if authority is not None:
        need(scope["captures"]==1 and label==authority.capture_label,
             "Explicit authority permits one matching fresh A0 or closed-A0-bound A1")
    root = Path(args.run_root).resolve() / label
    need(not root.exists(), "Fresh unique raw capture; no retries")
    check()
    fresh_host(api, admission=True)
    gpu = gpu_sample(timeout=1.)
    need(gpu["freeMiB"] >= LIMITS["gpuStartupFreeMiB"], "Existing GPU startup reserve")
    root.mkdir()
    (root / "temp").mkdir()
    spec = deepcopy(scope["specTemplate"])
    spec.update(captureLabel=label, priorClosedProof=previous, expectedPlanSha256=None, expectedTargetStates=None)
    if index:
        prior = parsed(pinned(previous))
        spec.update(expectedPlanSha256=prior["planSha256"], expectedTargetStates=prior["targetStates"])
    if authority is None:
        publish(root / "SPEC.json", spec)
        spec_pin=pin(root/"SPEC.json",32768)
    else:
        spec_pin=authority.spec_pin
        need(parsed(pinned(spec_pin))==spec,"Pre-materialized approved A0 spec must match exactly")
    pair.begin(label, spec_pin)
    job = process = members = cancellation = watchdog = None
    reason = None
    gpu_pending = None
    gpu_acknowledged_at = None
    progress = None
    ready = None
    gpu_samples = []
    conflict_observation = None
    began = time.perf_counter()
    cleanup_errors = []
    try:
        # Reuse qualified retained create/assign-before-resume/terminate/close.
        # Root launches this parent with mask20480; no new affinity algorithm.
        if authority is not None:authority.consume("outer-job")
        job = native.OwnedRunJob(api, native.RunLimits(7*GIB, 6*GIB, 2))
        need(job.usage()["affinity"] == 20480 and not job.usage()["flags"] & 0x1800,
             "Outer Job must preserve two physical cores and forbid all breakaway")
        cancellation = safety.OwnedJobCancellation(job.close)
        watchdog = safety.ProgressWatchdog(cancellation, began+300., clock=time.perf_counter)
        watchdog.start()  # Independent from both inner controller and parent native calls.
        argv = [str(Path(sys.executable).resolve()), "-I", "-B", "-X",
            "pycache_prefix="+str(Path(args.run_root).resolve()/"empty-pycache"), str(Path(__file__).resolve()),
            "--execute", "--scope", str(args.scope), "--scope-sha", args.scope_sha,
            "--hold-sha", args.hold_sha, "--run-root", str(args.run_root), "--descriptor", str(root/"OWNER.json")]
        if authority is not None:
            argv.extend(("--raw-a0-authority",authority.authority_pin["path"],"--raw-a0-sha",authority.authority_pin["sha256"]))
            authority.consume("controller-spawn")
        process = api.spawn_suspended(argv, root, job)
        parent = api.identity(api.api.GetCurrentProcess())
        nonce = authority.nonce if authority is not None else uuid.uuid4().hex
        publish(root / "OWNER.json", dict(schema="cat-raw-float-outer-descriptor/1", sourceRef=scope["sourceRef"],
            captureLabel=label, nonce=nonce, parent=parent, controller=process.identity, spec=spec_pin))
        members = RetainedOuterMembers(native, api, job, watchdog)
        import supervise
        need(pin(supervise.__file__) == scope["owner"]["supervisor"], "Actual pinned parent Supervisor helper")
        legacy = supervise.legacy
        windows = legacy.Windows()
        next_gpu = next_sources = 0.
        while process.poll() is None:
            tick = time.perf_counter()
            need(watchdog.heartbeat() is None, "Independent outer owner stopped")
            need(tick-began < LIMITS["workerSeconds"], "Independent raw capture deadline")
            current = members.capture()
            fresh_host(api, owned=current)
            controller_memory = api.sample((process,))
            need(controller_memory["ownedPrivate"] <= LIMITS["controlPrivateBytes"], "Controller private cap")
            if tick >= next_sources:
                check();output_budget(scope,args.run_root);next_sources = tick+1.
            # The existing full-host name policy is unchanged. A candidate is
            # exempt only after a newer census and exact live Job proof.
            observation = {}
            try:
                observe_host_conflicts(windows, legacy, members, observation)
            finally:
                if observation:
                    conflict_observation = observation
            if observation:
                need(observation["refusedCount"] == 0, "Game or unrelated renderer appeared")
            ready_path = root / "INNER_READY.json"
            if ready is None and ready_path.exists():
                ready = parsed(read_regular(ready_path, 16384))
                need(ready["nonce"] == nonce and ready["controller"] == process.identity
                     and ready["descriptor"] == pin(root / "OWNER.json",16384)
                     and ready["sourceRef"] == scope["sourceRef"] and ready["captureLabel"] == label
                     and ready["preSTART"] is True and ready["innerJobLimitBytes"] == 6*GIB
                     and members.contains(ready["renderer"]), "Exact live renderer must belong to retained outer set")
                fresh_host(api, admission=True)
                publish(root / "OUTER_ADMITTED.json", dict(schema="cat-raw-float-outer-admitted/1", nonce=nonce,
                    ready=pin(ready_path), renderer=ready["renderer"], controller=process.identity,
                    parent=parent, fullMembershipRetained=True))
                progress = GuardianPulse(root, nonce, process.identity, ready["renderer"], tick,
                    snapshot_reader=api.read_owned_atomic_snapshot)
            if ready is not None:
                progress.observe(tick)
            else:
                need(tick-began < 15., "Controller preSTART setup deadline")
            if tick >= next_gpu:
                try:
                    sample = gpu_sample(timeout=1.)
                    gpu_samples.append(dict(measuredAt=tick, **sample)); gpu_samples[:] = gpu_samples[-4:]
                    bad_gpu = sample["freeMiB"] < 2048
                except Exception:
                    bad_gpu = True
                next_gpu = time.perf_counter()+1.
                if bad_gpu and gpu_pending is None:
                    gpu_pending = time.perf_counter()
                    need(ready is not None, "GPU reserve refused before renderer readiness")
                    publish(root / "GPU_RELEASE_REQUEST.json", dict(schema="cat-raw-float-gpu-release/1", nonce=nonce,
                        controller=process.identity, renderer=ready["renderer"], reason="owned-raw-gpu-reserve"))
            if gpu_pending is not None:
                # Existing worker+Supervisor cleanup must ACK; a file alone does
                # not retire resources. If blocked, cancel the exact outer Job.
                if (root / "INNER_OWNER_FINISHED.json").exists():
                    need(ready is not None, "No cleanup acknowledgement before current renderer binding")
                    inner_acknowledgement(root, nonce, process.identity, ready["renderer"],
                        authority.authority_pin if authority is not None else None)
                    if gpu_acknowledged_at is None: gpu_acknowledged_at = time.perf_counter()
                    need(time.perf_counter()-gpu_acknowledged_at < 2., "Acknowledged controller still failed to retire")
                else:
                    need(time.perf_counter()-gpu_pending < 2., "GPU STOP cleanup acknowledgement expired")
            time.sleep(max(0., .1-(time.perf_counter()-tick)))
        need(process.wait(0) == 0 and ready is not None and gpu_pending is None,
             "Only natural clean worker completion qualifies A0/A1")
        finished = inner_acknowledgement(root, nonce, process.identity, ready["renderer"],
            authority.authority_pin if authority is not None else None)
        if authority is not None:
            inner_proof=finished["rawA0Authority"]
            need(inner_proof["complete"] is True and inner_proof["proofHandleClosed"] is True
                 and inner_proof["authority"]==authority.authority_pin and inner_proof["role"]=="controller"
                 and inner_proof["process"]==process.identity and inner_proof["consumed"]==["inner-job","START"],
                 "Actual controller authority retirement proof")
            pinned(inner_proof["claim"],16384)
        check()
        output_budget(scope,args.run_root)
        closure = members.finish(process)
        closure.update(gpuMonitorJoined=True, sourcePinsUnchanged=True, pid=ready["renderer"]["pid"],
                       gpuObservationMode="synchronous timeout-bounded queries; no monitor thread")
        cancellation.close()
        need(cancellation.completed and cancellation.error is None and watchdog.reason is None,
             "Existing idempotent outer Job cancellation/closure must complete")
        need(job.record["closeSucceeded"] is True, "Original outer Job handle closure required")
        need(watchdog.stop(), "Independent outer watchdog must join before parent certificate")
        worker_pin = pin(root / "supervisor/worker/RAW_WORKER_CLEANED.json")
        if authority is not None:
            worker=parsed(pinned(worker_pin))
            receipt=worker["rawA0Authority"]
            need(receipt["complete"] is True and receipt["proofHandleClosed"] is True
                 and receipt["role"]=="worker" and receipt["authority"]==authority.authority_pin
                 and receipt["process"]==ready["renderer"] and receipt["parent"]==process.identity
                 and receipt["consumed"]==["capture"],"Actual worker authority retirement proof")
            pinned(receipt["claim"],16384)
        proof = pair.close(worker_pin, finished["supervision"], closure, root/"RAW_CLOSED.json")
        publish(root/"OWNER_RESULT.json", dict(complete=True, label=label, proof=proof,
            job=job.record, closure=closure, gpuLastSamples=gpu_samples, qualityCredit=False,
            exportPhaseCommitted=False, full45minuteQualified=False))
        return proof
    except BaseException as error:
        reason = repr(error)
        pair.reject()
        if cancellation is not None:
            cancellation.close()  # Exact existing one-shot owner; no PID/name termination.
        raise
    finally:
        # Kill-on-close precedes logs/proof closes even if census/native wait
        # itself failed. Parent is independent from the child controller.
        if cancellation is not None:
            cancellation.close()
            if not cancellation.completed or cancellation.error is not None:
                cleanup_errors.append("outer close: "+str(cancellation.error))
        elif job is not None and job.handle is not None:
            try: job.close()
            except BaseException as cleanup: cleanup_errors.append("outer close: "+repr(cleanup))
        if watchdog is not None:
            try:
                need(watchdog.stop(), "Independent outer watchdog join failed")
            except BaseException as cleanup: cleanup_errors.append("outer watchdog: "+repr(cleanup))
        if members is not None:
            if reason is not None and cancellation is not None and cancellation.completed and cancellation.error is None:
                try:
                    terminal = members.wait_after_original_close()
                    need(terminal["complete"], "Not every retained member supplied positive terminal proof")
                except BaseException as cleanup: cleanup_errors.append("member terminal proof: "+repr(cleanup))
        if process is not None and process.handle is not None:
            wait_ms=0 if members is not None and members.terminal_after_close is not None else 1500
            try: process.wait(wait_ms)
            except BaseException as cleanup: cleanup_errors.append("controller exit: "+repr(cleanup))
            try: process.close()
            except BaseException as cleanup: cleanup_errors.append("controller proof: "+repr(cleanup))
        if members is not None:
            try: members.close()
            except BaseException as cleanup: cleanup_errors.append("member proofs: "+repr(cleanup))
        if reason is not None:
            publish(root/"OWNER_FAILURE.json", dict(complete=False, reason=reason, cleanupErrors=cleanup_errors,
                job=job.record if job else None,
                retainedTerminalProof=members.terminal_after_close if members else None,
                firstIncompleteMembershipCensus=members.first_incomplete_census if members else None,
                incompleteMembershipCensusCount=members.incomplete_census_count if members else 0,
                firstFailedMembershipCensus=members.first_failed_census if members else None,
                firstFailedMembershipCensusCaptureFailed=members.first_failed_census_capture_failed if members else False,
                hostConflictObservation=conflict_observation,
                guardianPulseObservation=progress.last_observation if progress is not None else None,
                qualityCredit=False, full45minuteQualified=False))
        need(not cleanup_errors, "Actual raw owner cleanup refused: "+repr(cleanup_errors))


def capture_sequence(scope, authority, pair):
    """Select the existing ordinals; one explicit A1 adopts only a closed A0.

    No process, Job, START or native API is touched here. The default generic
    A0->A1 sequence and the typed legacy one-A0 case retain their old ordering.
    """
    if authority is None:
        return range(scope["captures"]),None
    need(scope["captures"]==1,"Explicit authority permits one capture only")
    if authority.capture_label=="A0":return (0,),None
    need(authority.capture_label=="A1","Known one-capture authority label required")
    prior=authority.prior_closed_pin
    pair.adopt_closed_a0(prior,authority.prior_root_pin)
    return (1,),prior


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--scope-sha", required=True)
    parser.add_argument("--hold-sha", required=True)
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--descriptor", type=Path)
    parser.add_argument("--raw-a0-authority",type=Path)
    parser.add_argument("--raw-a0-sha")
    args = parser.parse_args()
    need(args.execute and sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize,
         "Exact explicit -I -B raw owner entry; no default execution")
    need(sys._xoptions.get("pycache_prefix") == str(args.run_root.resolve()/"empty-pycache")
         and not (args.run_root.resolve()/"empty-pycache").exists(), "Fresh absent owned source-cache prefix required")
    import resource_safety as safety
    if args.raw_a0_authority is None:
        need(args.raw_a0_sha is None,"No partial or ambient A0 authority")
        safety.require_released_hold()  # Old default path: canonical active HOLD still refuses.
    else:
        need(args.raw_a0_sha is not None and parsed(read_regular(safety.HOLD_PATH,32768)).get("active") is True,
             "Explicit scoped A0 must preserve the canonical active HOLD")
    need(pin(safety.HOLD_PATH)["sha256"] == args.hold_sha and pin(args.scope)["sha256"] == args.scope_sha,
         "Exact external authority/scope pins")
    scope = parsed(read_regular(args.scope, 128*1024))
    authority=None
    if args.raw_a0_authority is not None:
        from raw_a0_authority import bind_current_authority,BoundA0Safety
        authority=bind_current_authority(args.raw_a0_authority,args.raw_a0_sha,
            role="controller" if args.descriptor is not None else "parent",source_ref=scope["sourceRef"],
            run_root=args.run_root,nonce=scope["nonce"],spec_path=scope["a0Spec"]["path"],entry_path=__file__,owner=safety)
        safety=BoundA0Safety(safety,authority)
    original_hold = pin(safety.HOLD_PATH)
    def check():
        need(pin(safety.HOLD_PATH) == original_hold and pin(args.scope)["sha256"] == args.scope_sha,
             "Raw authority changed")
        sources(scope, safety)
    check()
    if args.descriptor is not None:
        return inner(args, scope, safety, check)
    root_host_preflight(scope["hostPreflight"])
    root = args.run_root.resolve()
    need(root.is_relative_to(Path(safety.HOLD_PATH).resolve().parents[2]/"_work")
         and root != root.parent and not root.exists(), "Fresh actual owned raw run root")
    output_roots=[root,Path(scope["paths"]["bank"]).resolve(),Path(scope["paths"]["scratch"]).resolve()]
    need(all(not p.exists() for p in output_roots)
         and all(a!=b and not a.is_relative_to(b) and not b.is_relative_to(a)
                 for i,a in enumerate(output_roots) for b in output_roots[i+1:]),
         "Fresh disjoint owned run/bank/scratch roots")
    output_budget(scope,root)
    native = load_pinned_module(scope["owner"]["ownedNative"], "cat_raw_owner_native_parent")
    api = native.Native()
    need(api.member(api.api.GetCurrentProcess(), None), "Independent Root guardian Job is required")
    fresh_host(api, admission=True)
    root.mkdir()
    pair = PairController(scope["sourceRef"], scope["rawAuthority"])
    accepted = []
    began = time.perf_counter()
    indices,prior=capture_sequence(scope,authority,pair)
    for index in indices:
        need(time.perf_counter()-began < 840., "Finite outer pair deadline")
        accepted.append(capture(index, args=args, scope=scope, safety=safety, native=native, api=api,
            check=check, pair=pair, previous=accepted[-1] if accepted else prior))
    check()
    result=dict(complete=True, accepted=accepted, nativeCaptures=len(accepted),
        maximumCaptures=2, maximumFilms=48, qualityCredit=False, exportPhaseCommitted=False,
        full45minuteQualified=False)
    if prior is not None:
        result.update(priorAcceptedA0=prior,cumulativeNativeCaptures=len(pair.closed))
    if authority is not None:result["rawA0Authority"]=authority.retire_receipt()
    publish(root/"PAIR_RESULT.json",result)


if __name__ == "__main__": main()
