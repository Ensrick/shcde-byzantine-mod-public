"""Pure incremental pressure decisions; never allocates, pauses or authorizes jobs.

Call before each declared bounded allocation/chunk, using fresh whole-host and
owned-job observations. The caller must honour QUIESCE, checkpoint/release at a
safe boundary and acknowledge quiescence. WAIT alone does not release memory.
Keep the existing Job, STOP, watchdog and native lifecycle protections outside
this policy. Never reset a policy per chunk to bypass recovery hysteresis.
"""
from dataclasses import dataclass
from enum import Enum
import math

GIB = 2**30
DEFAULT_JOB_BYTES = 21*2**28  # Legacy observation default; never stage authority.
MAX_JOB_BYTES = 6*GIB  # Planning arithmetic only; WorkEnvelope grants each role.
CURRENT_PRIVATE_ACCOUNTING = "job-member-current-private-sum"


def _integer(value, name, *, positive=False):
    if type(value) is not int or value < (1 if positive else 0):
        raise ValueError("Invalid " + name)


def _number(value, name, *, positive=False):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or positive and value == 0:
        raise ValueError("Invalid " + name)


class MemoryMode(str, Enum):
    RUN = "RUN"
    QUIESCE = "QUIESCE"
    WAIT = "WAIT"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class AdaptiveMemorySettings:
    physical_critical_bytes: int = 2*GIB
    physical_pause_bytes: int = 4*GIB
    physical_resume_bytes: int = 11*GIB//2
    commit_critical_bytes: int = 2*GIB
    commit_pause_bytes: int = 4*GIB
    commit_resume_bytes: int = 11*GIB//2
    burst_margin_bytes: int = GIB//4
    recovery_dwell_seconds: float = 2.
    max_sample_age_seconds: float = 1.
    max_query_seconds: float = .5

    def __post_init__(self):
        for prefix in ("physical", "commit"):
            values = [getattr(self, prefix + "_" + name + "_bytes") for name in ("critical", "pause", "resume")]
            for value in values:
                _integer(value, prefix + " watermark", positive=True)
            if not values[0] < values[1] < values[2]:
                raise ValueError("Watermarks must satisfy critical < pause < resume")
        _integer(self.burst_margin_bytes, "burst margin", positive=True)
        if any(self.burst_margin_bytes > getattr(self, p+"_resume_bytes")-getattr(self, p+"_pause_bytes")
               for p in ("physical", "commit")):
            raise ValueError("Burst margin exceeds recovery hysteresis")
        for name in ("recovery_dwell_seconds", "max_sample_age_seconds", "max_query_seconds"):
            _number(getattr(self, name), name, positive=True)
        if self.max_query_seconds > self.max_sample_age_seconds:
            raise ValueError("Query bound exceeds freshness bound")
        if self.max_sample_age_seconds > 1. or self.max_query_seconds > .5:
            raise ValueError("Freshness bounds may only narrow the existing telemetry limits")


@dataclass(frozen=True)
class MemoryObservation:
    """Fresh host counters and current private usage of exact owned Job members.

    The legacy observed_job_commit_bytes name holds the sequential sum of
    PROCESS_MEMORY_COUNTERS_EX.PrivateUsage, not exact atomic kernel Job charge.
    Stable membership and freshness are caller proofs. Historical Job peak is
    audit-only and is never supplied as current usage. The OS hard cap remains
    separately enforced; this planning estimate does not replace it.
    """
    total_physical_bytes: int
    available_physical_bytes: int
    process_commit_limit_bytes: int
    process_available_commit_bytes: int
    system_commit_limit_bytes: int
    system_available_commit_bytes: int
    system_commit_total_bytes: int
    observed_monotonic_seconds: float
    query_seconds: float
    own_working_set_bytes: int
    observed_job_commit_bytes: int
    owned_monotonic_seconds: float
    job_limit_bytes: int = DEFAULT_JOB_BYTES
    scope_process_count: int = 100
    commit_accounting: str = CURRENT_PRIVATE_ACCOUNTING

    def __post_init__(self):
        for name in ("total_physical_bytes", "process_commit_limit_bytes", "system_commit_limit_bytes", "job_limit_bytes"):
            _integer(getattr(self, name), name, positive=True)
        for name in ("available_physical_bytes", "process_available_commit_bytes", "system_available_commit_bytes",
                     "system_commit_total_bytes", "own_working_set_bytes", "observed_job_commit_bytes", "scope_process_count"):
            _integer(getattr(self, name), name)
        for name in ("observed_monotonic_seconds", "query_seconds", "owned_monotonic_seconds"):
            _number(getattr(self, name), name)
        if (self.available_physical_bytes > self.total_physical_bytes
                or self.own_working_set_bytes > self.total_physical_bytes
                or self.process_available_commit_bytes > self.process_commit_limit_bytes
                or self.system_commit_total_bytes > self.system_commit_limit_bytes
                or self.system_available_commit_bytes != self.system_commit_limit_bytes-self.system_commit_total_bytes
                or self.job_limit_bytes > MAX_JOB_BYTES or self.scope_process_count < 100):
            raise ValueError("Incoherent whole-host/owned-job counters")
        if type(self.commit_accounting) is not str or self.commit_accounting != CURRENT_PRIVATE_ACCOUNTING:
            raise ValueError("Qualified current Job-member private-sum accounting required")

    @classmethod
    def from_probe(cls, sample, *, own_working_set_bytes, observed_job_commit_bytes,
                   owned_monotonic_seconds, commit_accounting, job_limit_bytes=DEFAULT_JOB_BYTES):
        """Adapter for existing MemoryProbe data; invalid input raises, never admits.

        The caller supplies fresh current private bytes for the exact Job
        members and owned WS separately. A verified empty Job is zero. The
        private sum is not exact kernel Job charge; the hard OS cap is external.
        Neither prior peak, current private usage nor WS is subtracted from
        the requested commit growth.
        """
        if type(sample) is not dict or sample.get("schema") != "cat-native-memory-probe/1":
            raise ValueError("Invalid native memory sample")
        try:
            return cls(sample["totalPhysical"], sample["availablePhysical"], sample["processCommitLimit"],
                sample["processAvailableCommit"], sample["systemCommitLimit"], sample["systemAvailableCommit"],
                sample["systemCommitTotal"], sample["monotonicSeconds"], sample["querySeconds"],
                own_working_set_bytes, observed_job_commit_bytes, owned_monotonic_seconds,
                job_limit_bytes, sample["scopeProcessCount"], commit_accounting)
        except KeyError as error:
            raise ValueError("Incomplete native memory sample") from error


@dataclass(frozen=True)
class BoundedMemoryRequest:
    resident_target_bytes: int
    commit_growth_bytes: int

    def __post_init__(self):
        for name in ("resident_target_bytes", "commit_growth_bytes"):
            _integer(getattr(self, name), name)
            if getattr(self, name) > MAX_JOB_BYTES:
                raise ValueError("Declared bounded request exceeds maximum Job")


@dataclass(frozen=True)
class TotalJobBudgetRequest(BoundedMemoryRequest):
    """Explicit whole-Job ceiling with a conservative full host reservation.

    This opt-in request reserves commit_growth_bytes against FREE HOST commit,
    just like an ordinary request. Its separate total_job_commit_bytes is the
    whole-role Job target, not new private growth. No observed private bytes,
    working set or historical peak are credited against the host reservation.
    The policy requires this target to equal the unchanged actual Job cap.
    """
    total_job_commit_bytes: int

    def __post_init__(self):
        super().__post_init__()
        _integer(self.total_job_commit_bytes, "total Job budget", positive=True)
        if (self.total_job_commit_bytes > MAX_JOB_BYTES
                or self.commit_growth_bytes != self.total_job_commit_bytes):
            raise ValueError("Total Job budget requires its full host commit reservation")


@dataclass(frozen=True)
class PressureDecision:
    """Legacy projected_job_commit_bytes is private-sum plus full growth
    for BoundedMemoryRequest, or max(current private, explicit total target)
    for TotalJobBudgetRequest. Host commit always reserves the full growth.

    This planning forecast is not an atomic kernel Job accounting measurement.
    """
    mode: MemoryMode
    reason: str
    physical_growth_bytes: int = 0
    projected_available_physical_bytes: int = 0
    projected_available_commit_bytes: int = 0
    projected_job_commit_bytes: int = 0
    checkpoint_release: bool = False
    restart_required: bool = False
    recovery_remaining_seconds: float = 0.

    @property
    def allowed(self): return self.mode is MemoryMode.RUN

    @property
    def fatal(self): return self.mode is MemoryMode.CRITICAL


class AdaptiveMemoryPolicy:
    """One worker-lifetime state machine; decisions are requests, not OS actions."""
    def __init__(self, settings=None):
        self.settings = AdaptiveMemorySettings() if settings is None else settings
        if type(self.settings) is not AdaptiveMemorySettings:
            raise ValueError("Exact adaptive settings required")
        self.settings.__post_init__()
        self.mode = MemoryMode.WAIT
        self._pressured = False
        self._recovery_since = None
        self._last_now = self._last_host = self._last_owned = None
        self._job_limit = None
        self._fatal_reason = None

    def _critical(self, reason):
        self.mode = MemoryMode.CRITICAL
        self._fatal_reason = self._fatal_reason or reason
        self._recovery_since = None
        return PressureDecision(self.mode, self._fatal_reason)

    def request_quiescence(self):
        """External pressure may only make the policy more conservative.

        A parent with verified child closure can call this, then supply fresh
        observations with quiesced=True to use the same recovery/dwell rules.
        """
        if self._fatal_reason is None:
            self.mode = MemoryMode.QUIESCE
            self._pressured = True
            self._recovery_since = None

    def decide(self, observation, request, now, *, quiesced=False, stop_requested=False, watchdog_ok=True):
        if self._fatal_reason is not None:
            return self._critical(self._fatal_reason)
        if any(type(value) is not bool for value in (quiesced, stop_requested, watchdog_ok)):
            return self._critical("invalid-control-state")
        if stop_requested or not watchdog_ok:
            return self._critical("STOP" if stop_requested else "watchdog")
        if (type(observation) is not MemoryObservation
                or type(request) not in (BoundedMemoryRequest, TotalJobBudgetRequest)):
            return self._critical("invalid-telemetry-or-request")
        try:
            _number(now, "decision clock")
            observation.__post_init__(); request.__post_init__()
        except ValueError:
            return self._critical("invalid-telemetry-or-request")
        s, o = self.settings, observation
        if self._last_now is not None and now < self._last_now:
            return self._critical("clock-regressed")
        host_age, owned_age = now-o.observed_monotonic_seconds, now-o.owned_monotonic_seconds
        if (not 0 <= o.query_seconds <= s.max_query_seconds
                or not o.query_seconds <= host_age <= s.max_sample_age_seconds
                or not 0 <= owned_age <= s.max_sample_age_seconds):
            return self._critical("stale-or-slow-telemetry")
        if (self._last_host is not None and o.observed_monotonic_seconds <= self._last_host
                or self._last_owned is not None and o.owned_monotonic_seconds <= self._last_owned):
            return self._critical("reused-or-regressed-telemetry")
        if self._job_limit is not None and o.job_limit_bytes != self._job_limit:
            return self._critical("job-limit-changed")
        if self._last_now is not None and now-self._last_now > s.max_sample_age_seconds:
            self._recovery_since = None  # Unobserved time cannot establish recovery dwell.
        self._last_now, self._last_host, self._last_owned = now, o.observed_monotonic_seconds, o.owned_monotonic_seconds
        self._job_limit = o.job_limit_bytes
        commit_free = min(o.process_available_commit_bytes, o.system_available_commit_bytes)
        if (o.available_physical_bytes < s.physical_critical_bytes or commit_free < s.commit_critical_bytes
                or o.observed_job_commit_bytes > o.job_limit_bytes):
            return self._critical("critical-pressure-or-job-cap")
        growth = max(request.resident_target_bytes-o.own_working_set_bytes, 0)
        physical = o.available_physical_bytes-growth
        commit = commit_free-request.commit_growth_bytes
        if type(request) is TotalJobBudgetRequest:
            if request.total_job_commit_bytes != o.job_limit_bytes:
                return self._critical("total-job-budget-cap-mismatch")
            # A total ceiling is not a claim of fresh incremental allocation.
            # Keep host growth above fully charged; do not subtract private/WS.
            projected_job = max(o.observed_job_commit_bytes, request.total_job_commit_bytes)
        else:
            projected_job = o.observed_job_commit_bytes+request.commit_growth_bytes
        fits_job = projected_job <= o.job_limit_bytes
        current_safe = o.available_physical_bytes >= s.physical_pause_bytes and commit_free >= s.commit_pause_bytes
        physical_floor = s.physical_pause_bytes+(s.burst_margin_bytes if growth else 0)
        commit_floor = s.commit_pause_bytes+(s.burst_margin_bytes if request.commit_growth_bytes else 0)
        fits_run = current_safe and physical >= physical_floor and commit >= commit_floor and fits_job
        recovery_safe = (o.available_physical_bytes >= s.physical_resume_bytes
            and commit_free >= s.commit_resume_bytes
            and physical >= s.physical_pause_bytes+s.burst_margin_bytes
            and commit >= s.commit_pause_bytes+s.burst_margin_bytes and fits_job)

        def result(reason, remaining=0.):
            waiting = self.mode in (MemoryMode.QUIESCE, MemoryMode.WAIT)
            retained = o.own_working_set_bytes > 0 or o.observed_job_commit_bytes > 0
            return PressureDecision(self.mode, reason, growth, physical, commit, projected_job,
                waiting and retained, waiting and retained and not recovery_safe, remaining)

        if self.mode is MemoryMode.RUN:
            if fits_run:
                return result("bounded-growth-fits")
            self.mode = MemoryMode.QUIESCE
            self._pressured = True
            self._recovery_since = None
            return result("checkpoint-release-before-next-chunk")
        if self.mode is MemoryMode.QUIESCE:
            if not quiesced:
                return result("awaiting-quiescence-acknowledgement")
            self.mode = MemoryMode.WAIT
        if not self._pressured and fits_run:
            self.mode = MemoryMode.RUN
            return result("bootstrap-increment-fits")
        self._pressured = True
        if not recovery_safe:
            self._recovery_since = None
            return result("waiting-for-growth-headroom")
        if self._recovery_since is None:
            self._recovery_since = now
        remaining = max(0., s.recovery_dwell_seconds-(now-self._recovery_since))
        if remaining > 0:
            return result("recovery-dwell", remaining)
        self.mode = MemoryMode.RUN
        self._recovery_since = None
        return result("recovered-bounded-growth-fits")
