"""Fail-closed desktop reserves and bounded owned-job cancellation.

These source guards reduce known risks; they do not establish desktop
responsiveness or protect against kernel/driver stalls. No native API is used
by this module. The active incident hold is deliberately never released here.
"""
import json
import math
from pathlib import Path
import threading
import time

import work_envelope
assert Path(work_envelope.__file__).resolve() == Path(__file__).resolve().with_name('work_envelope.py')
WorkEnvelope = work_envelope.WorkEnvelope


GIB = 2**30
HOLD_PATH = Path(__file__).with_name('RESOURCE_SAFETY_HOLD.json')
MAX_SAMPLE_AGE = 1.
MAX_QUERY_SECONDS = .5
MAX_PROGRESS_GAP = 2.
WATCHDOG_INTERVAL = .1


class ResourceSafetyError(RuntimeError):
    pass


def _unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate hold key')
        value[key] = item
    return value


def _invalid_constant(value):
    raise ValueError('nonfinite hold constant: '+value)


def load_work_envelope(hold):
    """Pure authority seam; production has no legacy or missing-caps fallback."""
    return WorkEnvelope.from_hold(hold)


def require_released_hold(authority=None):
    """Default active-HOLD refusal; explicit typed one-capture admission is isolated."""
    if authority is not None:
        # Optional A0 is explicit object flow. No import, selector, environment
        # lookup or different canonical-HOLD semantics on the default path.
        from raw_a0_authority import RawA0Authority
        if type(authority) is not RawA0Authority:
            raise ResourceSafetyError('Exact typed one-A0 authority required')
        return authority.checked_hold(HOLD_PATH, WorkEnvelope)
    try:
        with HOLD_PATH.open('rb') as stream:
            raw = stream.read(32769)
        if len(raw) > 32768:
            raise ValueError('oversized hold')
        value = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
        if (type(value) is not dict or value.get('schema') != 'cat-export-resource-safety-hold/1'
                or type(value.get('active')) is not bool):
            raise ValueError('invalid hold schema/state')
        if value['active']:
            raise ResourceSafetyError('Heavy work is on desktop resource-safety HOLD; see '+str(HOLD_PATH))
        load_work_envelope(value)
    except ResourceSafetyError:
        raise
    except Exception as error:
        raise ResourceSafetyError('Desktop resource-safety HOLD is unreadable/invalid: '+str(HOLD_PATH)) from error
    return value


class DesktopReservePolicy:
    """Pure whole-host reserve policy; commit is never credited to owned jobs."""
    def validate(self, sample, now):
        if type(sample) is not dict or sample.get('schema') != 'cat-native-memory-probe/1':
            raise ResourceSafetyError('invalid-memory-telemetry')
        for key in ('totalPhysical', 'availablePhysical', 'processAvailableCommit',
                    'processCommitLimit', 'systemAvailableCommit', 'systemCommitTotal',
                    'systemCommitLimit', 'scopeProcessCount'):
            if type(sample.get(key)) is not int or sample[key] < 0:
                raise ResourceSafetyError('invalid-memory-telemetry: '+key)
        if (sample['totalPhysical'] <= 0 or sample['systemCommitLimit'] <= 0
                or sample['processCommitLimit'] <= 0
                or sample['availablePhysical'] > sample['totalPhysical']
                or sample['systemCommitTotal'] > sample['systemCommitLimit']
                or sample['systemAvailableCommit'] != sample['systemCommitLimit']-sample['systemCommitTotal']
                or sample['processAvailableCommit'] > sample['processCommitLimit']):
            raise ResourceSafetyError('invalid-memory-telemetry: counter bounds')
        measured, query = sample.get('monotonicSeconds'), sample.get('querySeconds')
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in (measured, query, now)):
            raise ResourceSafetyError('invalid-memory-telemetry: clock')
        # MemoryProbe records the beginning of its consecutive native reads.
        if not 0 <= query <= MAX_QUERY_SECONDS or not query <= now-measured <= MAX_SAMPLE_AGE:
            raise ResourceSafetyError('stale-or-slow-memory-telemetry')
        return dict(physicalReserveBytes=max(8*GIB, (sample['totalPhysical']+3)//4),
                    commitReserveBytes=max(8*GIB, (sample['systemCommitLimit']+4)//5))

    def reason(self, sample, now, *, resident=0, budget=0, admission=False, physical_credit=0):
        if (type(admission) is not bool or type(resident) is not int or resident < 0
                or type(budget) is not int or budget < 0 or type(physical_credit) is not int
                or not 0 <= physical_credit <= resident or physical_credit and not admission
                or admission and (resident == 0 or budget == 0)):
            raise ResourceSafetyError('invalid-memory-admission-bounds')
        reserves = self.validate(sample, now)
        physical, commit = reserves['physicalReserveBytes'], reserves['commitReserveBytes']
        if (sample['availablePhysical'] < physical or sample['processAvailableCommit'] < commit
                or sample['systemAvailableCommit'] < commit):
            return 'memory-reserve', reserves
        if admission and (sample['availablePhysical'] < resident-physical_credit+physical
                or sample['processAvailableCommit'] < budget+commit
                or sample['systemAvailableCommit'] < budget+commit):
            return 'insufficient-headroom-for-capped-pilot', reserves
        return None, reserves


class OwnedJobCancellation:
    """One close attempt shared by watchdog/finally; no foreign process control."""
    def __init__(self, close):
        self._close, self._lock, self.attempted, self.error = close, threading.Lock(), False, None
        self.fatal, self.completed = None, False

    def close(self):
        with self._lock:
            if self.attempted:
                return
            self.attempted = True
        # Do not hold the lock across an OS call: other cleanup can still proceed.
        try:
            self._close()
        except BaseException as error:
            self.error = repr(error)
            if not isinstance(error, Exception): self.fatal = error
        finally:
            self.completed = True


class ProgressWatchdog:
    """Independent, finite heartbeat observer; never samples OS telemetry itself.

    A stalled sampler/receipt/counter/conflict call cancels the owned Job once.
    Scheduling, the GIL, the OS and native close must still function. An outer
    process guardian remains necessary for a blocked supervisor/native close.
    """
    def __init__(self, cancel, deadline, *, clock=time.monotonic):
        self.cancel, self.deadline, self.clock = cancel, deadline, clock
        self.reason, self._stop, self._started = None, threading.Event(), False
        try:
            self.last_progress = self.read_clock()
            if type(deadline) not in (int, float) or not math.isfinite(deadline):
                raise ResourceSafetyError('invalid watchdog deadline')
        except BaseException:
            self.cancel.close()
            raise
        self._thread = threading.Thread(target=self._run, name='cat-owned-job-watchdog', daemon=True)

    def read_clock(self):
        now = self.clock()
        if type(now) not in (int, float) or not math.isfinite(now):
            raise ResourceSafetyError('invalid watchdog clock')
        return now

    def check(self):
        try:
            now = self.read_clock()
            if now < self.last_progress:
                self.reason = 'watchdog-invalid-clock'
            elif self.reason is None and now >= self.deadline:
                self.reason = 'pilot-timeout'
            elif self.reason is None and now-self.last_progress > MAX_PROGRESS_GAP:
                self.reason = 'supervision-progress-stalled'
        except BaseException:
            self.reason = 'watchdog-invalid-clock'
        if self.reason:
            self.cancel.close()
        return self.reason

    def heartbeat(self):
        if self.check() is None:
            # Use the already validated clock domain; the next check validates
            # any subsequent failure before refreshing progress again.
            try: self.last_progress = self.read_clock()
            except BaseException:
                self.reason = 'watchdog-invalid-clock'; self.cancel.close()
        return self.reason

    def _run(self):
        while not self._stop.wait(WATCHDOG_INTERVAL):
            if self.check():
                return

    def start(self):
        self._thread.start()
        self._started = True

    def stop(self):
        self._stop.set()
        if not self._started: return True
        self._thread.join(timeout=.25)
        return not self._thread.is_alive()
