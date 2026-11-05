"""Pure admission authority for the reviewed tiny CPU-only stage.

A missing envelope never releases work. This module reads no files, launches
nothing and cannot release the incident HOLD. The caller must supply current
worker bytes' SHA and renew this authority before native construction/START.
"""
import math
import re
from types import MappingProxyType

GIB = 2**30
MAX_JOB_BYTES, MAX_RESIDENT_BYTES, MAX_TIMEOUT_SECONDS = GIB//2, GIB//4, 30.
ALLOWED_WORKERS = frozenset((
    "runtime/cataphract-fast-export-20261102/bounded_mesh_cleanup_probe.py",
    "runtime/cataphract-fast-export-20261102/exact_tile_materials_probe.py"))
KEYS = frozenset(("schema", "stage", "maxJobBytes", "maxResidentBytes", "maxTimeoutSeconds",
    "blenderThreads", "allowedWorkers"))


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
        need(type(record) is dict and set(record) == KEYS
            and record["schema"] == "cat-tiny-cpu-work-envelope/1" and record["stage"] == "tiny-cpu-api",
            "Complete reviewed tiny CPU work envelope required")
        need(integer(record["maxJobBytes"], MAX_JOB_BYTES)
            and integer(record["maxResidentBytes"], MAX_RESIDENT_BYTES)
            and seconds(record["maxTimeoutSeconds"], MAX_TIMEOUT_SECONDS)
            and type(record["blenderThreads"]) is int and record["blenderThreads"] == 1,
            "Work envelope exceeds reviewed tiny stage bounds")
        workers = record["allowedWorkers"]
        need(type(workers) is list and 0 < len(workers) <= len(ALLOWED_WORKERS), "Explicit tiny worker authority required")
        allowed = {}
        for row in workers:
            need(type(row) is dict and set(row) == {"path", "sha256"}
                and type(row["path"]) is str and row["path"] in ALLOWED_WORKERS
                and row["path"] not in allowed and sha256(row["sha256"]), "Invalid tiny worker path/SHA authority")
            allowed[row["path"]] = row["sha256"]
        self.max_job, self.max_resident = record["maxJobBytes"], record["maxResidentBytes"]
        self.max_timeout, self.workers = record["maxTimeoutSeconds"], MappingProxyType(allowed)

    def validate_job(self, budget):
        need(integer(budget, self.max_job), "Job exceeds released work envelope")
        return True

    def validate_pilot(self, worker, worker_sha256, *, budget, resident, timeout, blender_threads,
            bank_capability=None, cycles_allocation_log=False, physical_prestart_credit=False):
        self.validate_job(budget)
        need(integer(resident, self.max_resident) and seconds(timeout, self.max_timeout)
            and type(blender_threads) is int and blender_threads == 1,
            "Pilot exceeds released work envelope")
        need(type(worker) is str and worker in self.workers and sha256(worker_sha256)
            and worker_sha256 == self.workers[worker], "Pilot worker path/SHA differs from released authority")
        need(bank_capability is None and cycles_allocation_log is False and physical_prestart_credit is False,
            "Tiny CPU stage forbids bank, allocation logging and preSTART credit modes")
        return True
