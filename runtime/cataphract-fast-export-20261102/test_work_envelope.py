"""Pure authority contracts; no files, native APIs, jobs or worker processes."""
from copy import deepcopy
import math
import unittest

import work_envelope as subject

WORKERS = sorted(subject.ALLOWED_WORKERS)


def authority():
    return dict(schema="cat-tiny-cpu-work-envelope/1", stage="tiny-cpu-api",
        maxJobBytes=subject.MAX_JOB_BYTES, maxResidentBytes=subject.MAX_RESIDENT_BYTES,
        maxTimeoutSeconds=30, blenderThreads=1,
        allowedWorkers=[dict(path=path, sha256=str(index+1)*64) for index, path in enumerate(WORKERS)])


def hold(**changes):
    value = dict(schema="cat-export-resource-safety-hold/1", active=False, workEnvelope=authority())
    value.update(changes)
    return value


def pilot(**changes):
    value = dict(worker=WORKERS[0], worker_sha256="1"*64, budget=subject.MAX_JOB_BYTES,
        resident=subject.MAX_RESIDENT_BYTES, timeout=30, blender_threads=1)
    value.update(changes)
    return value


class WorkEnvelopeTests(unittest.TestCase):
    def test_only_complete_released_authority_and_exact_boundaries_admit(self):
        envelope = subject.WorkEnvelope.from_hold(hold())
        self.assertTrue(envelope.validate_job(subject.MAX_JOB_BYTES))
        self.assertTrue(envelope.validate_job(1))
        self.assertTrue(envelope.validate_pilot(**pilot()))
        self.assertTrue(envelope.validate_pilot(**pilot(worker=WORKERS[1], worker_sha256="2"*64)))

    def test_active_malformed_and_missing_caps_do_not_release_old_defaults(self):
        values = [None, {}, [], hold(active=True), hold(active=0), hold(active=None), hold(schema="wrong")]
        missing = hold(); missing.pop("workEnvelope"); values.append(missing)
        for value in values:
            with self.subTest(value=value), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope.from_hold(value)
        envelope = subject.WorkEnvelope.from_hold(hold())
        for changes in (dict(budget=6*subject.GIB), dict(resident=6*subject.GIB), dict(timeout=600), dict(blender_threads=2)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                envelope.validate_pilot(**pilot(**changes))

    def test_missing_extra_or_wrong_stage_fields_fail_closed(self):
        records = [None, [], {}, dict(authority(), extra=True), dict(authority(), schema="wrong"),
            dict(authority(), stage="full-bank")]
        for key in authority():
            row = authority(); row.pop(key); records.append(row)
        for row in records:
            with self.subTest(record=row), self.assertRaises(subject.WorkEnvelopeError): subject.WorkEnvelope(row)

    def test_strict_positive_stage_bounds_refuse_bool_nonfinite_and_oversized_values(self):
        cases = {"maxJobBytes": (True, False, 0, -1, None, 1., subject.MAX_JOB_BYTES+1),
            "maxResidentBytes": (True, 0, -1, 1., None, subject.MAX_RESIDENT_BYTES+1),
            "maxTimeoutSeconds": (True, 0, -1, math.inf, math.nan, None, "30", 30.00001, 10**1000),
            "blenderThreads": (True, 0, 2, 1., None, "1")}
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(subject.WorkEnvelopeError):
                    subject.WorkEnvelope(dict(authority(), **{field: value}))

    def test_only_exact_two_canonical_paths_with_strict_sha_and_no_duplicates(self):
        invalid = [[], (), None, [dict(path=WORKERS[0], sha256="1"*64)]*2,
            authority()["allowedWorkers"]+[dict(path="foreign.py", sha256="1"*64)]]
        for path in ("../"+WORKERS[0], WORKERS[0].upper(), WORKERS[0].replace("/", "\\"),
                "/"+WORKERS[0], "C:/"+WORKERS[0], "runtime/other_probe.py", "runtime/../"+WORKERS[0]):
            invalid.append([dict(path=path, sha256="1"*64)])
        for digest in (None, True, "", "1"*63, "1"*65, "A"*64, "g"*64):
            invalid.append([dict(path=WORKERS[0], sha256=digest)])
        invalid.extend(([dict(path=WORKERS[0])], [dict(path=WORKERS[0], sha256="1"*64, extra=True)]))
        for workers in invalid:
            with self.subTest(workers=workers), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(authority(), allowedWorkers=workers))

    def test_current_worker_path_and_hash_both_must_match_before_native_boundary(self):
        envelope = subject.WorkEnvelope.from_hold(hold())
        for changes in (dict(worker="runtime/old_raw_dds.py"), dict(worker=WORKERS[1]),
                dict(worker_sha256="3"*64), dict(worker_sha256="A"*64), dict(worker_sha256=None)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                envelope.validate_pilot(**pilot(**changes))

    def test_job_and_pilot_runtime_bounds_do_not_coerce_or_infer_missing_estimate(self):
        envelope = subject.WorkEnvelope.from_hold(hold())
        for budget in (True, 0, -1, 1., None, subject.MAX_JOB_BYTES+1):
            with self.subTest(budget=budget), self.assertRaises(subject.WorkEnvelopeError): envelope.validate_job(budget)
        for field, values in {"resident": (None, True, 0, 1., subject.MAX_RESIDENT_BYTES+1),
                "timeout": (True, None, 0, math.nan, math.inf, 30.1), "blender_threads": (True, None, 2, 1.)}.items():
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(subject.WorkEnvelopeError):
                    envelope.validate_pilot(**pilot(**{field: value}))

    def test_extra_native_roles_are_explicitly_off_not_falsy_defaults(self):
        envelope = subject.WorkEnvelope.from_hold(hold())
        for changes in (dict(bank_capability=False), dict(bank_capability=object()),
                dict(cycles_allocation_log=True), dict(cycles_allocation_log=0),
                dict(physical_prestart_credit=True), dict(physical_prestart_credit=None)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                envelope.validate_pilot(**pilot(**changes))

    def test_authority_is_detached_and_can_only_narrow_supported_workers_and_caps(self):
        record = authority()
        record["allowedWorkers"] = [record["allowedWorkers"][0]]
        record["maxJobBytes"], record["maxResidentBytes"], record["maxTimeoutSeconds"] = 1024, 512, 1
        envelope = subject.WorkEnvelope(record)
        record["allowedWorkers"][0]["sha256"] = "3"*64
        record["maxJobBytes"] = subject.MAX_JOB_BYTES
        self.assertTrue(envelope.validate_pilot(**pilot(budget=1024, resident=512, timeout=1)))
        with self.assertRaises(subject.WorkEnvelopeError): envelope.validate_job(1025)
        with self.assertRaises(TypeError): envelope.workers[WORKERS[1]] = "2"*64


if __name__ == "__main__": unittest.main()
