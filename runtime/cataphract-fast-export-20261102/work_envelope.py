"""Pure admission authority for separately reviewed, finite qualification stages.

A missing envelope never releases work. This module reads no files, launches
nothing and cannot release the incident HOLD. The caller must supply current
worker bytes' SHA and renew this authority before native construction/START.
"""
import math
import re
from dataclasses import dataclass
from types import MappingProxyType

GIB = 2**30
MAX_JOB_BYTES, MAX_RESIDENT_BYTES, MAX_TIMEOUT_SECONDS = GIB//2, GIB//4, 30.
ALLOWED_WORKERS = frozenset((
    "runtime/cataphract-fast-export-20261102/bounded_mesh_cleanup_probe.py",
    "runtime/cataphract-fast-export-20261102/builtin_depth_fixture.py",
    "runtime/cataphract-fast-export-20261102/context_update_probe.py",
    "runtime/cataphract-fast-export-20261102/exact_tile_materials_probe.py",
    "runtime/cataphract-fast-export-20261102/pose_mesh_probe.py",
    "runtime/cataphract-fast-export-20261102/render_postprocess_probe.py"))
KEYS = frozenset(("schema", "stage", "maxJobBytes", "maxResidentBytes", "maxTimeoutSeconds",
    "blenderThreads", "allowedWorkers"))
GPU_MAX_JOB_BYTES, GPU_MAX_RESIDENT_BYTES, GPU_MAX_TIMEOUT_SECONDS = 4*GIB, 5*GIB//4, 45.
GPU_ALLOWED_WORKERS = frozenset((
    "runtime/cataphract-fast-export-20261102/gpu_safety_probe.py",
    "runtime/cataphract-fast-export-20261102/aov_split_probe.py"))
ACTOR_MAX_JOB_BYTES, ACTOR_MAX_RESIDENT_BYTES, ACTOR_MAX_TIMEOUT_SECONDS = 21*GIB//4, 3*GIB, 300.
ACTOR_ALLOWED_WORKERS = frozenset(("runtime/cataphract-fast-export-20261102/catalogue_slice_probe.py",))
PHASE_ALLOWED_WORKERS = frozenset(("runtime/cataphract-fast-export-20261102/catalogue_phase_probe.py",))
TRANSPORT_ALLOWED_WORKERS = frozenset(("runtime/cataphract-fast-export-20261102/catalogue_transport_control.py",))
REPEAT_ALLOWED_WORKERS = frozenset(("runtime/cataphract-fast-export-20261102/catalogue_repeat_probe.py",))
COMPOSITION_MAX_JOB_BYTES, COMPOSITION_MAX_RESIDENT_BYTES, COMPOSITION_MAX_TIMEOUT_SECONDS = GIB//2, GIB//2, 75.
COMPOSITION_ALLOWED_WORKERS = frozenset(("runtime/cataphract-fast-export-20261102/composition_quality_probe.py",))
ADAPTIVE_MAX_JOB_BYTES, ADAPTIVE_MAX_RESIDENT_BYTES, ADAPTIVE_MAX_TIMEOUT_SECONDS = GIB//8, GIB//16, 30.
ADAPTIVE_ALLOWED_WORKERS = frozenset(("runtime/cataphract-fast-export-20261102/adaptive_control_probe.py",))
ADAPTIVE_EXPORT_ALLOWED_WORKERS = frozenset(("runtime/cataphract-fast-export-20261102/action_export.py",))
ADAPTIVE_EXPORT_MAX_JOB_BYTES = 6*GIB
ADAPTIVE_EXPORT_MAX_RESIDENT_BYTES = 4*GIB
SAME_FILM_ALLOWED_WORKERS = frozenset(("runtime/cataphract-fast-export-20261102/actor_same_film_probe.py",))
SAME_FILM_MAX_RESIDENT_BYTES = 4*GIB


@dataclass(frozen=True)
class StagePolicy:
    schema: str
    max_job: int
    max_resident: int
    max_timeout: float
    threads: int
    workers: frozenset
    keys: frozenset
    allocation_log: bool
    required_record_fields: tuple = ()
    gpu_scope: bool = False
    worker_runtime: str = "blender"

    @property
    def requires_scoped_job(self):
        return self.gpu_scope or self.worker_runtime == "python"


STAGES = MappingProxyType({
    "tiny-cpu-api": StagePolicy("cat-tiny-cpu-work-envelope/1", MAX_JOB_BYTES, MAX_RESIDENT_BYTES,
        MAX_TIMEOUT_SECONDS, 1, ALLOWED_WORKERS, KEYS, False),
    "tiny-gpu-api": StagePolicy("cat-tiny-gpu-work-envelope/1", GPU_MAX_JOB_BYTES, GPU_MAX_RESIDENT_BYTES,
        GPU_MAX_TIMEOUT_SECONDS, 2, GPU_ALLOWED_WORKERS, KEYS | {"cyclesAllocationLog"}, True,
        (("cyclesAllocationLog", True),), True),
    "actor-single-film": StagePolicy("cat-actor-single-film-work-envelope/1", ACTOR_MAX_JOB_BYTES,
        ACTOR_MAX_RESIDENT_BYTES, ACTOR_MAX_TIMEOUT_SECONDS, 2, ACTOR_ALLOWED_WORKERS,
        KEYS | {"cyclesAllocationLog"}, True,
        (("cyclesAllocationLog", True),), True),
    "actor-single-phase": StagePolicy("cat-actor-single-phase-work-envelope/1", ACTOR_MAX_JOB_BYTES,
        ACTOR_MAX_RESIDENT_BYTES, ACTOR_MAX_TIMEOUT_SECONDS, 2, PHASE_ALLOWED_WORKERS,
        KEYS | {"cyclesAllocationLog"}, True,
        (("cyclesAllocationLog", True),), True),
    "actor-transport-control": StagePolicy("cat-actor-transport-control-work-envelope/1", ACTOR_MAX_JOB_BYTES,
        ACTOR_MAX_RESIDENT_BYTES, ACTOR_MAX_TIMEOUT_SECONDS, 2, TRANSPORT_ALLOWED_WORKERS,
        KEYS | {"cyclesAllocationLog"}, True,
        (("cyclesAllocationLog", True),), True),
    "actor-repeat-control": StagePolicy("cat-actor-repeat-control-work-envelope/1", ACTOR_MAX_JOB_BYTES,
        ACTOR_MAX_RESIDENT_BYTES, ACTOR_MAX_TIMEOUT_SECONDS, 2, REPEAT_ALLOWED_WORKERS,
        KEYS | {"cyclesAllocationLog"}, True,
        (("cyclesAllocationLog", True),), True),
    "actor-composition-qa": StagePolicy("cat-actor-composition-qa/1", COMPOSITION_MAX_JOB_BYTES,
        COMPOSITION_MAX_RESIDENT_BYTES, COMPOSITION_MAX_TIMEOUT_SECONDS, 1, COMPOSITION_ALLOWED_WORKERS,
        KEYS, False, worker_runtime="python"),
    "adaptive-cpu-control": StagePolicy("cat-adaptive-cpu-work-envelope/1", ADAPTIVE_MAX_JOB_BYTES,
        ADAPTIVE_MAX_RESIDENT_BYTES, ADAPTIVE_MAX_TIMEOUT_SECONDS, 1, ADAPTIVE_ALLOWED_WORKERS,
        KEYS, False, worker_runtime="python"),
    "adaptive-same-film-control": StagePolicy("cat-adaptive-same-film-control-work-envelope/1", ADAPTIVE_EXPORT_MAX_JOB_BYTES,
        SAME_FILM_MAX_RESIDENT_BYTES, ACTOR_MAX_TIMEOUT_SECONDS, 2, SAME_FILM_ALLOWED_WORKERS,
        KEYS | {"cyclesAllocationLog"}, True, (("cyclesAllocationLog", True),), True),
    "adaptive-export-phase": StagePolicy("cat-adaptive-export-phase-work-envelope/1", ADAPTIVE_EXPORT_MAX_JOB_BYTES,
        ADAPTIVE_EXPORT_MAX_RESIDENT_BYTES, ACTOR_MAX_TIMEOUT_SECONDS, 2, ADAPTIVE_EXPORT_ALLOWED_WORKERS,
        KEYS | {"cyclesAllocationLog"}, True, (("cyclesAllocationLog", True),), True)})


class WorkEnvelopeError(ValueError):
    pass


def need(value, message):
    if not value: raise WorkEnvelopeError(message)


def integer(value, limit):
    return type(value) is int and 0 < value <= limit


def seconds(value, limit):
    return type(value) in (int, float) and 0 < value <= limit and math.isfinite(value)


def sha256(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None


class WorkEnvelope:
    """Detached strict stage limits; no native-capable test/legacy fallback."""
    @classmethod
    def from_hold(cls, hold):
        need(type(hold) is dict and hold.get("schema") == "cat-export-resource-safety-hold/1"
            and hold.get("active") is False, "Explicit released HOLD required for work envelope")
        return cls(hold.get("workEnvelope"))

    def __init__(self, record):
        need(type(record) is dict and type(record.get("stage")) is str,
            "Complete reviewed staged work envelope required")
        profile = STAGES.get(record["stage"])
        need(profile is not None and set(record) == profile.keys and record["schema"] == profile.schema
            and all(record[key] is value for key, value in profile.required_record_fields),
            "Complete matching reviewed stage schema/roles required")
        need(integer(record["maxJobBytes"], profile.max_job)
            and integer(record["maxResidentBytes"], profile.max_resident)
            and seconds(record["maxTimeoutSeconds"], profile.max_timeout)
            and type(record["blenderThreads"]) is int and record["blenderThreads"] == profile.threads,
            "Work envelope exceeds reviewed stage bounds")
        workers = record["allowedWorkers"]
        need(type(workers) is list and 0 < len(workers) <= len(profile.workers), "Explicit staged worker authority required")
        allowed = {}
        for row in workers:
            need(type(row) is dict and set(row) == {"path", "sha256"}
                and type(row["path"]) is str and row["path"] in profile.workers
                and row["path"] not in allowed and sha256(row["sha256"]), "Invalid staged worker path/SHA authority")
            allowed[row["path"]] = row["sha256"]
        self.max_job, self.max_resident = record["maxJobBytes"], record["maxResidentBytes"]
        self.max_timeout, self.workers = record["maxTimeoutSeconds"], MappingProxyType(allowed)
        self.profile = profile

    def validate_job(self, budget):
        need(integer(budget, self.max_job), "Job exceeds released work envelope")
        return True

    @property
    def worker_runtime(self):
        return self.profile.worker_runtime

    def validate_native_job(self, budget, *, pilot_verified=False):
        """GPU and Python scopes forbid unscoped legacy Job callers at every size."""
        self.validate_job(budget)
        need(type(pilot_verified) is bool and (pilot_verified or not self.profile.requires_scoped_job),
            "This stage requires a freshly verified exact supervisor pilot before native Job construction")
        return True

    def validate_pilot(self, worker, worker_sha256, *, budget, resident, timeout, blender_threads,
            bank_capability=None, cycles_allocation_log=False, physical_prestart_credit=False,
            worker_runtime="blender"):
        self.validate_job(budget)
        need(integer(resident, self.max_resident) and seconds(timeout, self.max_timeout)
            and type(blender_threads) is int and blender_threads == self.profile.threads,
            "Pilot exceeds released work envelope")
        need(type(worker) is str and worker in self.workers and sha256(worker_sha256)
            and worker_sha256 == self.workers[worker], "Pilot worker path/SHA differs from released authority")
        need(type(worker_runtime) is str and worker_runtime == self.worker_runtime,
            "Pilot runtime differs from the fixed reviewed stage runtime")
        need((bank_capability is None or self.profile is STAGES["adaptive-export-phase"])
            and cycles_allocation_log is self.profile.allocation_log
            and physical_prestart_credit is False,
            "Stage requires its exact bank/logging role and forbids preSTART credit")
        return True
