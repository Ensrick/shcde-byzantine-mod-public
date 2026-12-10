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


def gpu_authority():
    return dict(schema="cat-tiny-gpu-work-envelope/1", stage="tiny-gpu-api",
        maxJobBytes=subject.GPU_MAX_JOB_BYTES, maxResidentBytes=subject.GPU_MAX_RESIDENT_BYTES,
        maxTimeoutSeconds=45, blenderThreads=2, cyclesAllocationLog=True,
        allowedWorkers=[dict(path=next(iter(subject.GPU_ALLOWED_WORKERS)), sha256="3"*64)])


def gpu_pilot(**changes):
    value = dict(worker=next(iter(subject.GPU_ALLOWED_WORKERS)), worker_sha256="3"*64,
        budget=4*subject.GIB, resident=5*subject.GIB//4, timeout=45, blender_threads=2,
        cycles_allocation_log=True)
    value.update(changes)
    return value


def actor_authority():
    return dict(schema="cat-actor-single-film-work-envelope/1", stage="actor-single-film",
        maxJobBytes=subject.ACTOR_MAX_JOB_BYTES, maxResidentBytes=subject.ACTOR_MAX_RESIDENT_BYTES,
        maxTimeoutSeconds=300, blenderThreads=2, cyclesAllocationLog=True,
        allowedWorkers=[dict(path=next(iter(subject.ACTOR_ALLOWED_WORKERS)), sha256="4"*64)])


def actor_pilot(**changes):
    value = dict(worker=next(iter(subject.ACTOR_ALLOWED_WORKERS)), worker_sha256="4"*64,
        budget=21*subject.GIB//4, resident=3*subject.GIB, timeout=300, blender_threads=2,
        cycles_allocation_log=True)
    value.update(changes)
    return value


def composition_authority():
    return dict(schema="cat-actor-composition-qa/1", stage="actor-composition-qa",
        maxJobBytes=subject.COMPOSITION_MAX_JOB_BYTES, maxResidentBytes=subject.COMPOSITION_MAX_RESIDENT_BYTES,
        maxTimeoutSeconds=75, blenderThreads=1,
        allowedWorkers=[dict(path=next(iter(subject.COMPOSITION_ALLOWED_WORKERS)), sha256="5"*64)])


def composition_pilot(**changes):
    value = dict(worker=next(iter(subject.COMPOSITION_ALLOWED_WORKERS)), worker_sha256="5"*64,
        budget=subject.GIB//2, resident=subject.GIB//2, timeout=75, blender_threads=1, worker_runtime="python")
    value.update(changes)
    return value


def phase_authority():
    return dict(actor_authority(), schema="cat-actor-single-phase-work-envelope/1", stage="actor-single-phase",
        allowedWorkers=[dict(path=next(iter(subject.PHASE_ALLOWED_WORKERS)), sha256="6"*64)])


def phase_pilot(**changes):
    value = dict(actor_pilot(), worker=next(iter(subject.PHASE_ALLOWED_WORKERS)), worker_sha256="6"*64)
    value.update(changes)
    return value


def transport_authority():
    return dict(actor_authority(), schema="cat-actor-transport-control-work-envelope/1",
        stage="actor-transport-control", allowedWorkers=[dict(
            path="runtime/cataphract-fast-export-20261102/catalogue_transport_control.py", sha256="7"*64)])


def transport_pilot(**changes):
    value = dict(actor_pilot(), worker=transport_authority()["allowedWorkers"][0]["path"], worker_sha256="7"*64)
    value.update(changes)
    return value


def repeat_authority():
    return dict(actor_authority(), schema="cat-actor-repeat-control-work-envelope/1",
        stage="actor-repeat-control", allowedWorkers=[dict(
            path="runtime/cataphract-fast-export-20261102/catalogue_repeat_probe.py", sha256="9"*64)])


def repeat_pilot(**changes):
    value = dict(actor_pilot(), worker=repeat_authority()["allowedWorkers"][0]["path"], worker_sha256="9"*64)
    value.update(changes)
    return value


def adaptive_authority():
    return dict(schema="cat-adaptive-cpu-work-envelope/1", stage="adaptive-cpu-control",
        maxJobBytes=128*2**20, maxResidentBytes=64*2**20, maxTimeoutSeconds=30, blenderThreads=1,
        allowedWorkers=[dict(path="runtime/cataphract-fast-export-20261102/adaptive_control_probe.py", sha256="a"*64)])


def adaptive_pilot(**changes):
    value = dict(worker=adaptive_authority()["allowedWorkers"][0]["path"], worker_sha256="a"*64,
        budget=128*2**20, resident=64*2**20, timeout=30, blender_threads=1, worker_runtime="python")
    value.update(changes)
    return value


def adaptive_export_authority():
    return dict(actor_authority(), schema="cat-adaptive-export-phase-work-envelope/1", stage="adaptive-export-phase", maxJobBytes=6*subject.GIB,
        allowedWorkers=[dict(path="runtime/cataphract-fast-export-20261102/action_export.py", sha256="b"*64)])


def adaptive_export_pilot(**changes):
    value = dict(actor_pilot(), budget=6*subject.GIB, worker=adaptive_export_authority()["allowedWorkers"][0]["path"], worker_sha256="b"*64)
    value.update(changes)
    return value


class AdaptiveExportWorkEnvelopeTests(unittest.TestCase):
    def test_exact_single_export_worker_actor_caps_blender_logging_and_scoped_job(self):
        own=subject.WorkEnvelope.from_hold(hold(workEnvelope=adaptive_export_authority()))
        self.assertTrue(own.validate_pilot(**adaptive_export_pilot()))
        self.assertEqual((own.max_job,own.max_resident,own.max_timeout,own.profile.threads),
            (6*subject.GIB,3*subject.GIB,300,2))
        self.assertEqual(own.worker_runtime,"blender")
        self.assertTrue(own.profile.gpu_scope);self.assertTrue(own.profile.allocation_log)
        self.assertTrue(own.profile.requires_scoped_job)
        self.assertEqual(own.profile.workers,{"runtime/cataphract-fast-export-20261102/action_export.py"})

    def test_only_new_profile_permits_parent_capability_while_worker_can_pass_none(self):
        own=subject.WorkEnvelope(adaptive_export_authority())
        self.assertTrue(own.validate_pilot(**adaptive_export_pilot(bank_capability=object())))
        self.assertTrue(own.validate_pilot(**adaptive_export_pilot(bank_capability=None)))
        cases=((authority(),pilot()),(gpu_authority(),gpu_pilot()),(actor_authority(),actor_pilot()),
            (composition_authority(),composition_pilot()),(phase_authority(),phase_pilot()),
            (transport_authority(),transport_pilot()),(repeat_authority(),repeat_pilot()),
            (adaptive_authority(),adaptive_pilot()))
        for row,args in cases:
            other=subject.WorkEnvelope(row)
            for cap in (False,object()):
                with self.subTest(stage=row["stage"],cap=cap),self.assertRaises(subject.WorkEnvelopeError):
                    other.validate_pilot(**dict(args,bank_capability=cap))
            with self.assertRaises(subject.WorkEnvelopeError):
                other.validate_pilot(**dict(args,worker=adaptive_export_pilot()["worker"],worker_sha256="b"*64))
            with self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(row,allowedWorkers=adaptive_export_authority()["allowedWorkers"]))
            with self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(adaptive_export_authority(),allowedWorkers=row["allowedWorkers"]))

    def test_exact_schema_keys_required_logging_and_positive_record_bounds(self):
        rows=[dict(adaptive_export_authority(),schema=phase_authority()["schema"]),
            dict(adaptive_export_authority(),stage="actor-single-phase"),
            dict(phase_authority(),stage="adaptive-export-phase"),dict(adaptive_export_authority(),adaptiveMemory={}),
            dict(adaptive_export_authority(),workerRuntime="blender")]
        for key in adaptive_export_authority():
            row=adaptive_export_authority();row.pop(key);rows.append(row)
        for field,values in {"maxJobBytes":(True,0,6*subject.GIB+1),
                "maxResidentBytes":(True,0,4*subject.GIB+1),"maxTimeoutSeconds":(True,math.inf,300.01),
                "blenderThreads":(True,1,2.),"cyclesAllocationLog":(False,0,1,None)}.items():
            rows.extend(dict(adaptive_export_authority(),**{field:value}) for value in values)
        for row in rows:
            with self.subTest(row=row),self.assertRaises(subject.WorkEnvelopeError):subject.WorkEnvelope(row)
        with self.assertRaises(subject.WorkEnvelopeError):
            subject.WorkEnvelope.from_hold(hold(active=True,workEnvelope=adaptive_export_authority()))

    def test_parent_capability_does_not_bypass_any_caps_runtime_sha_or_prestart_gate(self):
        own=subject.WorkEnvelope(adaptive_export_authority())
        for changes in (dict(budget=6*subject.GIB+1),dict(resident=3*subject.GIB+1),dict(timeout=300.01),
                dict(blender_threads=1),dict(blender_threads=True),dict(worker_runtime="python"),
                dict(cycles_allocation_log=False),dict(cycles_allocation_log=1),dict(worker_sha256="0"*64),
                dict(physical_prestart_credit=True),dict(physical_prestart_credit=0)):
            with self.subTest(changes=changes),self.assertRaises(subject.WorkEnvelopeError):
                own.validate_pilot(**adaptive_export_pilot(bank_capability=object(),**changes))

    def test_every_fitting_job_requires_fresh_exact_supervised_scope(self):
        own=subject.WorkEnvelope(adaptive_export_authority())
        for budget in (1,subject.GIB//2,4*subject.GIB,6*subject.GIB):
            with self.subTest(budget=budget),self.assertRaises(subject.WorkEnvelopeError):own.validate_native_job(budget)
        self.assertTrue(own.validate_native_job(6*subject.GIB,pilot_verified=True))
        for value in (None,0,1,"true"):
            with self.subTest(value=value),self.assertRaises(subject.WorkEnvelopeError):
                own.validate_native_job(1,pilot_verified=value)


class AdaptiveCPUWorkEnvelopeTests(unittest.TestCase):
    def test_isolated_python_scope_has_exact_caps_keys_and_sole_worker(self):
        own = subject.WorkEnvelope.from_hold(hold(workEnvelope=adaptive_authority()))
        self.assertTrue(own.validate_pilot(**adaptive_pilot()))
        self.assertEqual((own.max_job, own.max_resident, own.max_timeout, own.profile.threads),
            (128*2**20, 64*2**20, 30, 1))
        self.assertEqual(own.worker_runtime, "python")
        self.assertEqual(own.profile.keys, subject.KEYS)
        self.assertFalse(own.profile.gpu_scope)
        self.assertFalse(own.profile.allocation_log)
        self.assertTrue(own.profile.requires_scoped_job)
        self.assertEqual(own.profile.workers, {adaptive_pilot()["worker"]})

    def test_schema_keys_and_positive_caps_fail_closed_without_selectors(self):
        rows = [dict(adaptive_authority(), schema=authority()["schema"]),
            dict(adaptive_authority(), stage="tiny-cpu-api"), dict(authority(), stage="adaptive-cpu-control"),
            dict(adaptive_authority(), workerRuntime="python"), dict(adaptive_authority(), cyclesAllocationLog=False),
            dict(adaptive_authority(), adaptiveMemory={})]
        for key in adaptive_authority():
            row = adaptive_authority(); row.pop(key); rows.append(row)
        for field, values in {"maxJobBytes": (True, 0, 128*2**20+1),
                "maxResidentBytes": (True, 0, 64*2**20+1), "maxTimeoutSeconds": (True, math.inf, 30.01),
                "blenderThreads": (True, 2, 1.)}.items():
            rows.extend(dict(adaptive_authority(), **{field:value}) for value in values)
        for row in rows:
            with self.subTest(row=row), self.assertRaises(subject.WorkEnvelopeError): subject.WorkEnvelope(row)
        with self.assertRaises(subject.WorkEnvelopeError):
            subject.WorkEnvelope.from_hold(hold(active=True, workEnvelope=adaptive_authority()))

    def test_runtime_caps_hash_and_no_bank_credit_or_logging_modes(self):
        own = subject.WorkEnvelope(adaptive_authority())
        args = adaptive_pilot(); args.pop("worker_runtime")
        with self.assertRaises(subject.WorkEnvelopeError): own.validate_pilot(**args)
        for changes in (dict(budget=128*2**20+1), dict(resident=64*2**20+1), dict(timeout=30.01),
                dict(blender_threads=2), dict(blender_threads=True), dict(worker_runtime="blender"),
                dict(worker_runtime=None), dict(cycles_allocation_log=True), dict(cycles_allocation_log=0),
                dict(bank_capability=False), dict(bank_capability=object()), dict(physical_prestart_credit=True),
                dict(physical_prestart_credit=0), dict(worker_sha256="0"*64)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_pilot(**adaptive_pilot(**changes))

    def test_fresh_exact_supervisor_scope_is_required_at_every_job_size(self):
        own = subject.WorkEnvelope(adaptive_authority())
        for budget in (1, 64*2**20, 128*2**20):
            with self.subTest(budget=budget), self.assertRaises(subject.WorkEnvelopeError): own.validate_native_job(budget)
        self.assertTrue(own.validate_native_job(128*2**20, pilot_verified=True))
        for value in (None, 0, 1, "true"):
            with self.subTest(value=value), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_native_job(1, pilot_verified=value)

    def test_adaptive_membership_does_not_enter_any_existing_role_or_the_reverse(self):
        own = subject.WorkEnvelope(adaptive_authority())
        cases = ((authority(), pilot()), (gpu_authority(), gpu_pilot()), (actor_authority(), actor_pilot()),
            (composition_authority(), composition_pilot()), (phase_authority(), phase_pilot()),
            (transport_authority(), transport_pilot()), (repeat_authority(), repeat_pilot()))
        for row, args in cases:
            other = subject.WorkEnvelope(row)
            with self.subTest(stage=row["stage"]), self.assertRaises(subject.WorkEnvelopeError):
                other.validate_pilot(**dict(args, worker=adaptive_pilot()["worker"], worker_sha256="a"*64))
            with self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(row, allowedWorkers=adaptive_authority()["allowedWorkers"]))
            with self.assertRaises(subject.WorkEnvelopeError):
                own.validate_pilot(**adaptive_pilot(worker=args["worker"], worker_sha256=args["worker_sha256"]))
            with self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(adaptive_authority(), allowedWorkers=row["allowedWorkers"]))
        for path in ("../adaptive_control_probe.py", adaptive_pilot()["worker"].upper(), "action_export.py"):
            with self.subTest(path=path), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(adaptive_authority(), allowedWorkers=[dict(path=path, sha256="a"*64)]))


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

    def test_only_exact_canonical_paths_with_strict_sha_and_no_duplicates(self):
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

    def test_asset_free_pose_mesh_fixture_requires_unchanged_cpu_stage_limits(self):
        path = "runtime/cataphract-fast-export-20261102/pose_mesh_probe.py"
        record = authority()
        record["allowedWorkers"] = [dict(path=path, sha256="3"*64)]
        envelope = subject.WorkEnvelope(record)
        self.assertTrue(envelope.validate_pilot(**pilot(worker=path, worker_sha256="3"*64)))
        for changes in (dict(budget=subject.MAX_JOB_BYTES+1), dict(resident=subject.MAX_RESIDENT_BYTES+1),
                dict(timeout=30.1), dict(blender_threads=2), dict(cycles_allocation_log=True)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                envelope.validate_pilot(**pilot(worker=path, worker_sha256="3"*64, **changes))


    def test_asset_free_postprocess_fixture_requires_unchanged_cpu_roles(self):
        path = "runtime/cataphract-fast-export-20261102/render_postprocess_probe.py"
        record = authority(); record["allowedWorkers"] = [dict(path=path, sha256="8"*64)]
        own = subject.WorkEnvelope(record)
        self.assertTrue(own.validate_pilot(**pilot(worker=path, worker_sha256="8"*64)))
        self.assertEqual((own.max_job, own.max_resident, own.max_timeout, own.profile.threads),
            (subject.GIB//2, subject.GIB//4, 30, 1))
        self.assertEqual(own.worker_runtime, "blender")
        self.assertFalse(own.profile.allocation_log)
        self.assertFalse(own.profile.gpu_scope)
        for changes in (dict(budget=subject.GIB//2+1), dict(resident=subject.GIB//4+1),
                dict(timeout=30.01), dict(blender_threads=2), dict(cycles_allocation_log=True),
                dict(worker_runtime="python"), dict(bank_capability=object()), dict(physical_prestart_credit=True)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_pilot(**pilot(worker=path, worker_sha256="8"*64, **changes))
        for other in (gpu_authority(), actor_authority(), phase_authority(),
                composition_authority(), transport_authority()):
            with self.subTest(stage=other["stage"]), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(other, allowedWorkers=record["allowedWorkers"]))


class ContextWorkEnvelopeTests(unittest.TestCase):
    def test_context_observation_uses_only_existing_tiny_cpu_caps_and_roles(self):
        path = "runtime/cataphract-fast-export-20261102/context_update_probe.py"
        record = authority(); record["allowedWorkers"] = [dict(path=path, sha256="8"*64)]
        own = subject.WorkEnvelope(record)
        self.assertTrue(own.validate_pilot(**pilot(worker=path, worker_sha256="8"*64)))
        self.assertEqual((own.max_job, own.max_resident, own.max_timeout, own.profile.threads),
            (subject.GIB//2, subject.GIB//4, 30, 1))
        self.assertEqual(own.worker_runtime, "blender")
        self.assertFalse(own.profile.allocation_log or own.profile.gpu_scope)
        for changes in (dict(budget=subject.GIB//2+1), dict(resident=subject.GIB//4+1),
                dict(timeout=30.01), dict(blender_threads=2), dict(cycles_allocation_log=True),
                dict(worker_runtime="python"), dict(bank_capability=object()), dict(physical_prestart_credit=True),
                dict(worker_sha256="0"*64)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                request = pilot(worker=path, worker_sha256="8"*64); request.update(changes)
                own.validate_pilot(**request)
        for other in (gpu_authority(), actor_authority(), phase_authority(), transport_authority(),
                repeat_authority(), composition_authority()):
            with self.subTest(stage=other["stage"]), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(other, allowedWorkers=record["allowedWorkers"]))


class GpuWorkEnvelopeTests(unittest.TestCase):
    def test_split_aov_requires_only_existing_gpu_caps_roles_and_scoped_jobs(self):
        path = "runtime/cataphract-fast-export-20261102/aov_split_probe.py"
        record = gpu_authority(); record["allowedWorkers"] = [dict(path=path, sha256="8"*64)]
        own = subject.WorkEnvelope(record)
        args = gpu_pilot(worker=path, worker_sha256="8"*64)
        self.assertTrue(own.validate_pilot(**args))
        self.assertEqual((own.max_job, own.max_resident, own.max_timeout, own.profile.threads),
            (4*subject.GIB, 5*subject.GIB//4, 45, 2))
        self.assertEqual(own.worker_runtime, "blender")
        self.assertTrue(own.profile.allocation_log and own.profile.gpu_scope and own.profile.requires_scoped_job)
        with self.assertRaises(subject.WorkEnvelopeError): own.validate_native_job(1)
        self.assertTrue(own.validate_native_job(4*subject.GIB, pilot_verified=True))
        for changes in (dict(budget=4*subject.GIB+1), dict(resident=5*subject.GIB//4+1), dict(timeout=45.01),
                dict(blender_threads=1), dict(cycles_allocation_log=False), dict(worker_runtime="python"),
                dict(bank_capability=object()), dict(physical_prestart_credit=True), dict(worker_sha256="0"*64)):
            request = dict(args, **changes)
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_pilot(**request)
        for other in (authority(), actor_authority(), phase_authority(), transport_authority(),
                repeat_authority(), composition_authority()):
            with self.subTest(stage=other["stage"]), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(other, allowedWorkers=record["allowedWorkers"]))

    def test_separately_explicit_gpu_record_admits_only_fixed_gpu_role(self):
        record = dict(hold(), workEnvelope=gpu_authority())
        envelope = subject.WorkEnvelope.from_hold(record)
        self.assertTrue(envelope.validate_pilot(**gpu_pilot()))
        self.assertTrue(envelope.validate_native_job(4*subject.GIB, pilot_verified=True))
        self.assertEqual((subject.MAX_JOB_BYTES, subject.MAX_RESIDENT_BYTES, subject.MAX_TIMEOUT_SECONDS),
            (subject.GIB//2, subject.GIB//4, 30.))
        self.assertEqual(len(subject.ALLOWED_WORKERS), 6)

    def test_stage_and_schema_pair_keys_and_required_logging_cannot_be_inferred(self):
        records = [dict(gpu_authority(), schema=authority()["schema"]),
            dict(authority(), stage="tiny-gpu-api"), dict(gpu_authority(), stage="tiny-cpu-api"),
            dict(gpu_authority(), stage="full-bank"), dict(gpu_authority(), stage=[]),
            dict(gpu_authority(), mode="production"), dict(authority(), cyclesAllocationLog=False)]
        for key in gpu_authority():
            value = gpu_authority(); value.pop(key); records.append(value)
        for value in (False, 0, 1, None, "true"):
            records.append(dict(gpu_authority(), cyclesAllocationLog=value))
        for record in records:
            with self.subTest(record=record), self.assertRaises(subject.WorkEnvelopeError): subject.WorkEnvelope(record)

    def test_worker_roles_do_not_cross_stage_even_at_smaller_budgets(self):
        cpu, gpu = subject.WorkEnvelope(authority()), subject.WorkEnvelope(gpu_authority())
        with self.assertRaises(subject.WorkEnvelopeError):
            cpu.validate_pilot(**gpu_pilot(budget=subject.MAX_JOB_BYTES, resident=subject.MAX_RESIDENT_BYTES,
                timeout=30, blender_threads=1, cycles_allocation_log=False))
        for worker in WORKERS:
            with self.subTest(worker=worker), self.assertRaises(subject.WorkEnvelopeError):
                gpu.validate_pilot(**gpu_pilot(worker=worker))
        for workers in ([dict(path=WORKERS[0], sha256="1"*64)],
                gpu_authority()["allowedWorkers"]*2, [], authority()["allowedWorkers"]):
            with self.subTest(workers=workers), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(gpu_authority(), allowedWorkers=workers))

    def test_gpu_caps_threads_and_logging_runtime_flags_are_strict(self):
        envelope = subject.WorkEnvelope(gpu_authority())
        for changes in (dict(budget=True), dict(budget=4*subject.GIB+1), dict(resident=5*subject.GIB//4+1),
                dict(timeout=45.0001), dict(timeout=math.nan), dict(timeout=math.inf), dict(blender_threads=1),
                dict(blender_threads=True), dict(cycles_allocation_log=False), dict(cycles_allocation_log=1),
                dict(cycles_allocation_log=None), dict(bank_capability=False), dict(bank_capability=object()),
                dict(physical_prestart_credit=True), dict(physical_prestart_credit=0)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                envelope.validate_pilot(**gpu_pilot(**changes))
        missing = gpu_pilot(); missing.pop("cycles_allocation_log")
        with self.assertRaises(subject.WorkEnvelopeError): envelope.validate_pilot(**missing)
        for field, value in (("maxJobBytes", 4*subject.GIB+1), ("maxResidentBytes", 5*subject.GIB//4+1),
                ("maxTimeoutSeconds", 45.0001), ("blenderThreads", 1), ("blenderThreads", True)):
            with self.subTest(field=field), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(gpu_authority(), **{field: value}))

    def test_unscoped_native_gpu_jobs_refuse_even_with_legacy_fitting_budget(self):
        envelope = subject.WorkEnvelope(gpu_authority())
        for budget in (1, subject.GIB//2, 7*subject.GIB//2, 4*subject.GIB):
            with self.subTest(budget=budget), self.assertRaises(subject.WorkEnvelopeError):
                envelope.validate_native_job(budget)
        for verified in (None, 0, 1, "true"):
            with self.subTest(verified=verified), self.assertRaises(subject.WorkEnvelopeError):
                envelope.validate_native_job(subject.GIB, pilot_verified=verified)
        self.assertTrue(subject.WorkEnvelope(authority()).validate_native_job(subject.MAX_JOB_BYTES))

    def test_registry_is_immutable_and_gpu_worker_sha_is_detached(self):
        record = gpu_authority()
        envelope = subject.WorkEnvelope(record)
        record["allowedWorkers"][0]["sha256"] = "0"*64
        self.assertTrue(envelope.validate_pilot(**gpu_pilot()))
        with self.assertRaises(TypeError): subject.STAGES["full-bank"] = subject.STAGES["tiny-gpu-api"]
        with self.assertRaises(AttributeError): subject.STAGES["tiny-gpu-api"].threads = 4


class ActorWorkEnvelopeTests(unittest.TestCase):
    def test_exact_actor_film_scope_and_old_stage_memberships_remain_explicit(self):
        envelope = subject.WorkEnvelope(actor_authority())
        self.assertTrue(envelope.validate_pilot(**actor_pilot()))
        self.assertTrue(envelope.validate_native_job(21*subject.GIB//4, pilot_verified=True))
        self.assertEqual(subject.ACTOR_ALLOWED_WORKERS,
            {"runtime/cataphract-fast-export-20261102/catalogue_slice_probe.py"})
        self.assertEqual(subject.GPU_ALLOWED_WORKERS,
            {"runtime/cataphract-fast-export-20261102/gpu_safety_probe.py",
             "runtime/cataphract-fast-export-20261102/aov_split_probe.py"})
        self.assertEqual(subject.ALLOWED_WORKERS, {
            "runtime/cataphract-fast-export-20261102/bounded_mesh_cleanup_probe.py",
            "runtime/cataphract-fast-export-20261102/builtin_depth_fixture.py",
            "runtime/cataphract-fast-export-20261102/context_update_probe.py",
            "runtime/cataphract-fast-export-20261102/exact_tile_materials_probe.py",
            "runtime/cataphract-fast-export-20261102/pose_mesh_probe.py",
            "runtime/cataphract-fast-export-20261102/render_postprocess_probe.py"})
        self.assertFalse(subject.STAGES["tiny-cpu-api"].gpu_scope)
        self.assertTrue(subject.STAGES["tiny-gpu-api"].gpu_scope)
        self.assertTrue(subject.STAGES["actor-single-film"].gpu_scope)

    def test_no_worker_membership_crosses_any_stage_even_when_caps_fit(self):
        cases = ((authority(), pilot()), (gpu_authority(), gpu_pilot()), (actor_authority(), actor_pilot()))
        for index, (record, own) in enumerate(cases):
            envelope = subject.WorkEnvelope(record)
            for other_index, (other_record, other) in enumerate(cases):
                if index == other_index: continue
                with self.subTest(stage=record["stage"], worker=other["worker"]), self.assertRaises(subject.WorkEnvelopeError):
                    envelope.validate_pilot(**dict(own, worker=other["worker"], worker_sha256=other["worker_sha256"]))
                with self.subTest(stage=record["stage"], record=other_record["stage"]), self.assertRaises(subject.WorkEnvelopeError):
                    subject.WorkEnvelope(dict(record, allowedWorkers=other_record["allowedWorkers"]))

    def test_actor_schema_stage_keys_logging_and_bounds_cannot_be_inferred_or_widened(self):
        records = [dict(actor_authority(), schema=gpu_authority()["schema"]),
            dict(actor_authority(), stage="tiny-gpu-api"), dict(gpu_authority(), stage="actor-single-film"),
            dict(actor_authority(), stage="actor-full-phase"), dict(actor_authority(), fullPhase=True)]
        for key in actor_authority():
            record = actor_authority(); record.pop(key); records.append(record)
        for field, values in {"maxJobBytes": (True, 0, 21*subject.GIB//4+1),
                "maxResidentBytes": (True, 0, 3*subject.GIB+1), "maxTimeoutSeconds": (True, math.nan, 300.01),
                "blenderThreads": (True, 1, 2.), "cyclesAllocationLog": (False, 0, 1, None)}.items():
            records.extend(dict(actor_authority(), **{field: value}) for value in values)
        for record in records:
            with self.subTest(record=record), self.assertRaises(subject.WorkEnvelopeError): subject.WorkEnvelope(record)

    def test_actor_runtime_caps_and_roles_reject_before_native_and_asset_boundary(self):
        envelope = subject.WorkEnvelope(actor_authority())
        for changes in (dict(budget=21*subject.GIB//4+1), dict(resident=3*subject.GIB+1), dict(timeout=300.01),
                dict(blender_threads=1), dict(cycles_allocation_log=False), dict(bank_capability=object()),
                dict(physical_prestart_credit=True), dict(worker_sha256="0"*64)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                envelope.validate_pilot(**actor_pilot(**changes))
        for name in ("catalogue_gpu_probe.py", "action_export.py", "pose_fanout_probe.py", "shield_frozen_render.py"):
            with self.subTest(name=name), self.assertRaises(subject.WorkEnvelopeError):
                envelope.validate_pilot(**actor_pilot(worker="runtime/cataphract-fast-export-20261102/"+name))

    def test_all_gpu_scopes_refuse_unscoped_direct_jobs_including_small_legacy_helpers(self):
        for record in (gpu_authority(), actor_authority()):
            envelope = subject.WorkEnvelope(record)
            for budget in (1, subject.GIB//2, 4*subject.GIB):
                with self.subTest(stage=record["stage"], budget=budget), self.assertRaises(subject.WorkEnvelopeError):
                    envelope.validate_native_job(budget)


class CompositionWorkEnvelopeTests(unittest.TestCase):
    def test_python_runtime_is_fixed_only_for_the_single_composition_stage(self):
        own = subject.WorkEnvelope(composition_authority())
        self.assertEqual(own.worker_runtime, "python")
        self.assertTrue(own.validate_pilot(**composition_pilot()))
        self.assertFalse(own.profile.gpu_scope)
        self.assertTrue(own.profile.requires_scoped_job)
        self.assertEqual(subject.COMPOSITION_ALLOWED_WORKERS,
            {"runtime/cataphract-fast-export-20261102/composition_quality_probe.py"})
        for record, args in ((authority(), pilot()), (gpu_authority(), gpu_pilot()), (actor_authority(), actor_pilot())):
            other = subject.WorkEnvelope(record)
            self.assertEqual(other.worker_runtime, "blender")
            self.assertTrue(other.validate_pilot(**args))
            with self.assertRaises(subject.WorkEnvelopeError): other.validate_pilot(**dict(args, worker_runtime="python"))

    def test_exact_schema_keys_caps_and_no_runtime_or_logging_selector(self):
        records = [dict(composition_authority(), schema=authority()["schema"]),
            dict(composition_authority(), stage="tiny-cpu-api"),
            dict(authority(), stage="actor-composition-qa"),
            dict(composition_authority(), workerRuntime="python"),
            dict(composition_authority(), cyclesAllocationLog=False)]
        for key in composition_authority():
            row = composition_authority(); row.pop(key); records.append(row)
        for field, values in {"maxJobBytes": (True, 0, subject.GIB//2+1),
                "maxResidentBytes": (True, 0, subject.GIB//2+1), "maxTimeoutSeconds": (True, math.inf, 75.01),
                "blenderThreads": (True, 2, 1.)}.items():
            records.extend(dict(composition_authority(), **{field: value}) for value in values)
        for row in records:
            with self.subTest(row=row), self.assertRaises(subject.WorkEnvelopeError): subject.WorkEnvelope(row)

    def test_runtime_caps_roles_and_default_blender_do_not_authorize_python(self):
        own = subject.WorkEnvelope(composition_authority())
        args = composition_pilot(); args.pop("worker_runtime")
        with self.assertRaises(subject.WorkEnvelopeError): own.validate_pilot(**args)
        for changes in (dict(worker_runtime="blender"), dict(worker_runtime=None), dict(worker_runtime=True),
                dict(worker_runtime="Python"), dict(budget=subject.GIB//2+1), dict(resident=subject.GIB//2+1),
                dict(timeout=75.01), dict(blender_threads=2), dict(cycles_allocation_log=True),
                dict(bank_capability=object()), dict(physical_prestart_credit=True), dict(worker_sha256="0"*64)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_pilot(**composition_pilot(**changes))

    def test_all_seven_stages_refuse_other_worker_memberships(self):
        cases = ((authority(), pilot()), (gpu_authority(), gpu_pilot()), (actor_authority(), actor_pilot()),
            (composition_authority(), composition_pilot()), (phase_authority(), phase_pilot()),
            (transport_authority(), transport_pilot()), (repeat_authority(), repeat_pilot()))
        for i, (record, args) in enumerate(cases):
            own = subject.WorkEnvelope(record)
            for j, (other, other_args) in enumerate(cases):
                if i == j: continue
                with self.subTest(stage=record["stage"], other=other["stage"]), self.assertRaises(subject.WorkEnvelopeError):
                    own.validate_pilot(**dict(args, worker=other_args["worker"], worker_sha256=other_args["worker_sha256"]))
                with self.assertRaises(subject.WorkEnvelopeError):
                    subject.WorkEnvelope(dict(record, allowedWorkers=other["allowedWorkers"]))

    def test_python_cpu_scope_refuses_unscoped_jobs_even_with_fitting_legacy_cap(self):
        own = subject.WorkEnvelope(composition_authority())
        for budget in (1, subject.GIB//4, subject.GIB//2):
            with self.subTest(budget=budget), self.assertRaises(subject.WorkEnvelopeError): own.validate_native_job(budget)
        self.assertTrue(own.validate_native_job(subject.GIB//2, pilot_verified=True))
        self.assertTrue(subject.WorkEnvelope(authority()).validate_native_job(subject.GIB//2))


class PhaseWorkEnvelopeTests(unittest.TestCase):
    def test_phase_is_a_distinct_sole_worker_with_identical_reviewed_actor_caps(self):
        own = subject.WorkEnvelope(phase_authority())
        self.assertTrue(own.validate_pilot(**phase_pilot()))
        self.assertEqual((own.max_job, own.max_resident, own.max_timeout, own.profile.threads),
            (21*subject.GIB//4, 3*subject.GIB, 300, 2))
        self.assertEqual(own.worker_runtime, 'blender')
        self.assertTrue(own.profile.allocation_log)
        self.assertTrue(own.profile.gpu_scope)
        self.assertTrue(own.profile.requires_scoped_job)
        self.assertEqual(own.profile.workers,
            {'runtime/cataphract-fast-export-20261102/catalogue_phase_probe.py'})
        self.assertEqual(subject.ACTOR_ALLOWED_WORKERS,
            {'runtime/cataphract-fast-export-20261102/catalogue_slice_probe.py'})

    def test_phase_schema_stage_keys_and_required_logging_are_exact(self):
        records = [dict(phase_authority(), schema=actor_authority()['schema']),
            dict(phase_authority(), stage='actor-single-film'),
            dict(actor_authority(), stage='actor-single-phase'),
            dict(phase_authority(), stage='actor-full-bank'),
            dict(phase_authority(), workerRuntime='blender'), dict(phase_authority(), fullBank=True)]
        for key in phase_authority():
            row=phase_authority();row.pop(key);records.append(row)
        for value in (False, 0, 1, None, 'true'):
            records.append(dict(phase_authority(), cyclesAllocationLog=value))
        for row in records:
            with self.subTest(row=row), self.assertRaises(subject.WorkEnvelopeError): subject.WorkEnvelope(row)

    def test_phase_caps_and_roles_cannot_be_widened_or_coerced(self):
        own=subject.WorkEnvelope(phase_authority())
        for changes in (dict(budget=21*subject.GIB//4+1), dict(resident=3*subject.GIB+1), dict(timeout=300.01),
                dict(blender_threads=True), dict(blender_threads=1), dict(cycles_allocation_log=False),
                dict(cycles_allocation_log=1), dict(physical_prestart_credit=True), dict(bank_capability=object()),
                dict(worker_runtime='python'), dict(worker_sha256='0'*64)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_pilot(**phase_pilot(**changes))
        for field,value in (('maxJobBytes',21*subject.GIB//4+1),('maxResidentBytes',3*subject.GIB+1),
                ('maxTimeoutSeconds',300.01),('blenderThreads',1)):
            with self.subTest(field=field), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(phase_authority(),**{field:value}))

    def test_phase_native_job_requires_fresh_scoped_supervisor_at_every_fitting_budget(self):
        own=subject.WorkEnvelope(phase_authority())
        for budget in (1,subject.GIB//2,4*subject.GIB,21*subject.GIB//4):
            with self.subTest(budget=budget), self.assertRaises(subject.WorkEnvelopeError): own.validate_native_job(budget)
        self.assertTrue(own.validate_native_job(21*subject.GIB//4,pilot_verified=True))
        for value in (None,0,1,'true'):
            with self.subTest(value=value), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_native_job(1,pilot_verified=value)

    def test_phase_authority_detaches_sha_and_can_only_narrow_the_single_path(self):
        row=phase_authority();own=subject.WorkEnvelope(row)
        row['allowedWorkers'][0]['sha256']='0'*64
        self.assertTrue(own.validate_pilot(**phase_pilot()))
        with self.assertRaises(TypeError): own.workers['foreign.py']='6'*64
        for name in ('catalogue_slice_probe.py','action_export.py','catalogue_gpu_probe.py'):
            path='runtime/cataphract-fast-export-20261102/'+name
            with self.subTest(path=path),self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(phase_authority(),allowedWorkers=[dict(path=path,sha256='6'*64)]))


class TransportWorkEnvelopeTests(unittest.TestCase):
    def test_transport_is_distinct_fixed_blender_scope_with_unchanged_actor_caps(self):
        own = subject.WorkEnvelope(transport_authority())
        self.assertTrue(own.validate_pilot(**transport_pilot()))
        self.assertEqual((own.max_job, own.max_resident, own.max_timeout, own.profile.threads),
            (21*subject.GIB//4, 3*subject.GIB, 300, 2))
        self.assertEqual(own.worker_runtime, "blender")
        self.assertTrue(own.profile.allocation_log)
        self.assertTrue(own.profile.gpu_scope)
        self.assertTrue(own.profile.requires_scoped_job)
        self.assertEqual(own.profile.workers,
            {"runtime/cataphract-fast-export-20261102/catalogue_transport_control.py"})
        self.assertEqual(subject.PHASE_ALLOWED_WORKERS,
            {"runtime/cataphract-fast-export-20261102/catalogue_phase_probe.py"})
        self.assertEqual(subject.COMPOSITION_ALLOWED_WORKERS,
            {"runtime/cataphract-fast-export-20261102/composition_quality_probe.py"})

    def test_transport_stage_schema_keys_and_allocation_role_fail_closed(self):
        records = [dict(transport_authority(), schema=phase_authority()["schema"]),
            dict(transport_authority(), stage="actor-single-phase"),
            dict(phase_authority(), stage="actor-transport-control"),
            dict(transport_authority(), stage="actor-full-bank"),
            dict(transport_authority(), workerRuntime="blender"),
            dict(transport_authority(), diagnostic_compositor=True)]
        for key in transport_authority():
            row = transport_authority(); row.pop(key); records.append(row)
        for value in (False, 0, 1, None, "true"):
            records.append(dict(transport_authority(), cyclesAllocationLog=value))
        for row in records:
            with self.subTest(row=row), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(row)
        with self.assertRaises(subject.WorkEnvelopeError):
            subject.WorkEnvelope.from_hold(hold(active=True, workEnvelope=transport_authority()))

    def test_transport_caps_and_runtime_roles_reject_before_any_native_boundary(self):
        own = subject.WorkEnvelope(transport_authority())
        for changes in (dict(budget=21*subject.GIB//4+1), dict(resident=3*subject.GIB+1), dict(timeout=300.01),
                dict(blender_threads=True), dict(blender_threads=1), dict(cycles_allocation_log=False),
                dict(cycles_allocation_log=1), dict(physical_prestart_credit=True), dict(bank_capability=object()),
                dict(worker_runtime="python"), dict(worker_sha256="0"*64)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_pilot(**transport_pilot(**changes))
        for field, value in (("maxJobBytes",21*subject.GIB//4+1), ("maxResidentBytes",3*subject.GIB+1),
                ("maxTimeoutSeconds",300.01), ("maxTimeoutSeconds",math.inf), ("blenderThreads",1)):
            with self.subTest(field=field, value=value), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(transport_authority(), **{field:value}))

    def test_transport_requires_fresh_supervised_scope_at_every_fitting_job_size(self):
        own = subject.WorkEnvelope(transport_authority())
        for budget in (1, subject.GIB//2, 4*subject.GIB, 21*subject.GIB//4):
            with self.subTest(budget=budget), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_native_job(budget)
        self.assertTrue(own.validate_native_job(21*subject.GIB//4, pilot_verified=True))
        for value in (None, 0, 1, "true"):
            with self.subTest(value=value), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_native_job(1, pilot_verified=value)

    def test_transport_detaches_exact_sha_and_forbids_other_worker_or_runtime_selectors(self):
        row = transport_authority(); own = subject.WorkEnvelope(row)
        row["allowedWorkers"][0]["sha256"] = "0"*64
        self.assertTrue(own.validate_pilot(**transport_pilot()))
        with self.assertRaises(TypeError): own.workers["foreign.py"] = "7"*64
        for path in ("catalogue_phase_probe.py", "catalogue_slice_probe.py", "action_export.py",
                "composition_quality_probe.py", "../catalogue_transport_control.py"):
            path = "runtime/cataphract-fast-export-20261102/" + path
            with self.subTest(path=path), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(transport_authority(),
                    allowedWorkers=[dict(path=path, sha256="7"*64)]))


class RepeatWorkEnvelopeTests(unittest.TestCase):
    def test_repeat_is_distinct_sole_worker_with_unchanged_actor_caps_and_scope(self):
        own = subject.WorkEnvelope(repeat_authority())
        self.assertTrue(own.validate_pilot(**repeat_pilot()))
        self.assertEqual((own.max_job, own.max_resident, own.max_timeout, own.profile.threads),
            (21*subject.GIB//4, 3*subject.GIB, 300, 2))
        self.assertEqual(own.worker_runtime, "blender")
        self.assertTrue(own.profile.allocation_log)
        self.assertTrue(own.profile.gpu_scope)
        self.assertTrue(own.profile.requires_scoped_job)
        self.assertEqual(own.profile.workers,
            {"runtime/cataphract-fast-export-20261102/catalogue_repeat_probe.py"})
        for budget in (1, subject.GIB//2, 4*subject.GIB, 21*subject.GIB//4):
            with self.subTest(budget=budget), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_native_job(budget)
        self.assertTrue(own.validate_native_job(21*subject.GIB//4, pilot_verified=True))
        for value in (None, 0, 1, "true"):
            with self.subTest(value=value), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_native_job(1, pilot_verified=value)

    def test_repeat_schema_keys_and_required_logging_cannot_be_inferred(self):
        records = [dict(repeat_authority(), schema=transport_authority()["schema"]),
            dict(repeat_authority(), stage="actor-transport-control"),
            dict(transport_authority(), stage="actor-repeat-control"),
            dict(repeat_authority(), stage="actor-full-bank"),
            dict(repeat_authority(), workerRuntime="blender"), dict(repeat_authority(), nativeJobs=2)]
        for key in repeat_authority():
            row = repeat_authority(); row.pop(key); records.append(row)
        for value in (False, 0, 1, None, "true"):
            records.append(dict(repeat_authority(), cyclesAllocationLog=value))
        for row in records:
            with self.subTest(row=row), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(row)
        with self.assertRaises(subject.WorkEnvelopeError):
            subject.WorkEnvelope.from_hold(hold(active=True, workEnvelope=repeat_authority()))

    def test_repeat_caps_and_roles_reject_before_any_native_boundary(self):
        own = subject.WorkEnvelope(repeat_authority())
        for changes in (dict(budget=True), dict(budget=21*subject.GIB//4+1), dict(resident=3*subject.GIB+1),
                dict(timeout=300.01), dict(timeout=math.inf), dict(blender_threads=True), dict(blender_threads=1),
                dict(cycles_allocation_log=False), dict(cycles_allocation_log=1), dict(physical_prestart_credit=True),
                dict(bank_capability=object()), dict(worker_runtime="python"), dict(worker_sha256="0"*64)):
            with self.subTest(changes=changes), self.assertRaises(subject.WorkEnvelopeError):
                own.validate_pilot(**repeat_pilot(**changes))
        for field, value in (("maxJobBytes",21*subject.GIB//4+1), ("maxResidentBytes",3*subject.GIB+1),
                ("maxTimeoutSeconds",300.01), ("maxTimeoutSeconds",math.inf), ("blenderThreads",1)):
            with self.subTest(field=field, value=value), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(repeat_authority(), **{field:value}))

    def test_repeat_detaches_sha_and_refuses_other_worker_path_spellings(self):
        row = repeat_authority(); own = subject.WorkEnvelope(row)
        row["allowedWorkers"][0]["sha256"] = "0"*64
        self.assertTrue(own.validate_pilot(**repeat_pilot()))
        with self.assertRaises(TypeError): own.workers["foreign.py"] = "9"*64
        for path in ("catalogue_phase_probe.py", "catalogue_transport_control.py", "action_export.py",
                "../catalogue_repeat_probe.py", "CATALOGUE_REPEAT_PROBE.PY"):
            path = "runtime/cataphract-fast-export-20261102/" + path
            with self.subTest(path=path), self.assertRaises(subject.WorkEnvelopeError):
                subject.WorkEnvelope(dict(repeat_authority(), allowedWorkers=[dict(path=path, sha256="9"*64)]))


if __name__ == "__main__": unittest.main()
