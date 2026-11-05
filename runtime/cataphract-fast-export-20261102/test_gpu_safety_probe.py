"""Source/fake-boundary controls only; no Blender/GPU/Windows API is invoked."""
from contextlib import nullcontext, redirect_stderr
import hashlib
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gpu_safety_probe as subject
import work_envelope
from test_work_envelope import authority
from test_cycles_readback_probe import native_fields, records, stats


DEVICE_ID = "CUDA_NVIDIA GeForce RTX 3080 Ti_0000:01:00_OptiX"
NONCE = "1234-987654321"


def native_argv():
    return ["blender.exe", "--background", "--factory-startup", "-t", "2", "--python-exit-code", "1",
        "--debug-cycles", "--verbose", "3", "--python", str(Path(subject.__file__).resolve())]


def log_bytes():
    setup = "All OptiX knobs on default.\nBuffer allocate: __sbt, 864 bytes.\nUsing AVX2 CPU kernels.\n"
    job = "Path tracing on: " + subject.GPU_NAME + " (OptiX) [" + DEVICE_ID + "]\nRendered 64 samples in 0.003 seconds\n"
    return ("CAT_GPU_SAFETY_BEGIN " + NONCE + "\n" + setup + job*6 + "CAT_GPU_SAFETY_END " + NONCE + "\n").encode()


def fake_owner():
    owner = object.__new__(subject.GpuSafetyFixture)
    devices = [NS(id="CPU", name="CPU", type="CPU", use=True),
        NS(id=DEVICE_ID, name=subject.GPU_NAME, type="OPTIX", use=False)]
    prefs = NS(compute_device_type="CUDA", devices=devices, get_devices=lambda: None)
    render = NS(threads_mode="FIXED", threads=2, use_motion_blur=False, resolution_percentage=100,
        use_border=False, use_crop_to_border=False, use_compositing=False, use_sequencer=False,
        resolution_x=32, resolution_y=32)
    cycles = NS(device="CPU", samples=64, seed=0, use_animated_seed=False, use_adaptive_sampling=False,
        use_denoising=False, shading_system=False, filter_width=1.5, pixel_filter_type="BOX")
    owner.scene = NS(cycles=cycles, render=render, view_layers=[object()])
    owner.bpy = NS(context=NS(preferences=NS(addons={"cycles": NS(preferences=prefs)}),
        temp_override=lambda **options: nullcontext(), view_layer=NS(update=lambda: None)))
    owner.owned = dict(meshes=[NS(vertices=[1, 2, 3, 4])], materials=[object()], lights=[1, 2], images=[])
    owner.result, owner.gpu_saved, owner.log_nonce = {}, None, NONCE
    return owner, prefs


class AuthorityTests(unittest.TestCase):
    def test_only_three_worker_arguments_and_no_abbreviations(self):
        args = subject.parse_args(["--out", "owned", "--start-token", "START", "--source-ref", "a"*40])
        self.assertEqual(args.out, Path("owned"))
        for extra in ("--scene", "--input", "--device", "--shader-mode", "--factor", "--samples", "--o"):
            with self.subTest(extra=extra), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                subject.parse_args(["--out", "owned", "--start-token", "START", "--source-ref", "a"*40, extra, "x"])

    def test_early_hold_refuses_before_native_contract_pin_start_or_import(self):
        argv = native_argv() + ["--", "--out", "owned", "--start-token", "START", "--source-ref", "a"*40]
        with patch.object(sys, "argv", argv), patch.object(subject.safety, "require_released_hold",
                side_effect=subject.safety.ResourceSafetyError("active hold")), \
                patch.object(subject, "native_contract") as native, patch.object(subject, "pin_sources") as pins:
            with self.assertRaisesRegex(subject.safety.ResourceSafetyError, "active hold"):
                subject.main()
            native.assert_not_called()
            pins.assert_not_called()

    def test_current_cpu_authority_cannot_authorize_gpu_worker(self):
        record = dict(schema="cat-export-resource-safety-hold/1", active=False, workEnvelope=authority())
        with patch.object(subject.safety, "require_released_hold", return_value=record):
            with self.assertRaises(work_envelope.WorkEnvelopeError): subject.authorize()

    def test_future_authority_receives_exact_worker_digest_and_fixed_limits(self):
        permit = Mock()
        record = {"workEnvelope": {"reviewed": "test boundary only"}}
        with patch.object(subject.safety, "require_released_hold", return_value=record), \
                patch.object(subject.safety, "load_work_envelope", return_value=permit):
            self.assertEqual(subject.authorize(), record["workEnvelope"])
        permit.validate_pilot.assert_called_once_with(subject.WORKER,
            hashlib.sha256(Path(subject.__file__).read_bytes()).hexdigest(), budget=4*2**30,
            resident=5*2**28, timeout=45., blender_threads=2, bank_capability=None,
            cycles_allocation_log=True, physical_prestart_credit=False)

    def test_native_command_rejects_scene_optional_flags_and_queue_override(self):
        with patch.object(subject.os, "environ", {}):
            subject.native_contract(native_argv())
            for extra in ("actor.blend", "--render-frame", "--python-expr"):
                with self.subTest(extra=extra), self.assertRaises(RuntimeError):
                    subject.native_contract(native_argv() + [extra])
            wrong = native_argv(); wrong[4] = "1"
            with self.assertRaises(RuntimeError): subject.native_contract(wrong)
        with patch.object(subject.os, "environ", {"CYCLES_CONCURRENT_STATES_FACTOR": "0.25"}):
            with self.assertRaisesRegex(RuntimeError, "default"): subject.native_contract(native_argv())

    def test_hard_cap_rejects_bool_float_zero_and_over_limit(self):
        self.assertEqual(subject.validate_budget(4*2**30), 4*2**30)
        for value in (True, 4., 0, -1, 4*2**30+1):
            with self.subTest(value=value), self.assertRaises(RuntimeError): subject.validate_budget(value)

    def test_oversized_start_job_refuses_before_output_or_bpy(self):
        argv = native_argv() + ["--", "--out", "owned", "--start-token", "START", "--source-ref", "a"*40]
        with patch.object(sys, "argv", argv), patch.object(subject, "authorize"), \
                patch.object(subject.os, "environ", {}), patch.object(subject, "pin_sources", return_value={}), \
                patch.dict(sys.modules, {"assembly_probe": NS(await_budget=lambda path: 4*2**30+1)}), \
                patch.object(subject, "allocation_unit") as allocation:
            with self.assertRaisesRegex(RuntimeError, "<=4GiB"): subject.main()
            allocation.assert_not_called()


class ExecutionEvidenceTests(unittest.TestCase):
    def test_actual_ordered_optix_spans_required_even_with_cpu_kernel_initialization(self):
        proof = subject.parse_native_log(log_bytes(), DEVICE_ID, NONCE)
        self.assertTrue(proof["verified"])
        self.assertEqual(len(proof["jobs"]), 6)
        self.assertEqual(proof["log_sha256"], hashlib.sha256(log_bytes()).hexdigest())
        self.assertTrue(all(row["sampling_seconds"] == .003 for row in proof["jobs"]))
        self.assertTrue(subject.parse_native_log(log_bytes().replace(b"\n", b"\r\n"), DEVICE_ID, NONCE)["verified"])

    def test_device_or_incomplete_or_extra_or_wrong_sample_spans_refuse(self):
        data = log_bytes()
        variants = [data.replace(b"(OptiX)", b"(CPU)", 1), data.replace(b"64 samples", b"32 samples", 1),
            data.replace(b"0.003", b"nan", 1), data.replace(b"0.003", b"46", 1),
            data.rsplit(b"Rendered 64", 1)[0], data + data, data.replace(b"Path tracing on:", b"No device:", 1),
            data.replace(b"__sbt", b"other"), b"", b"x"*(subject.MAX_LOG_BYTES+1)]
        for index, raw in enumerate(variants):
            with self.subTest(index=index), self.assertRaises(RuntimeError): subject.parse_native_log(raw, DEVICE_ID, NONCE)
        with self.assertRaises(RuntimeError): subject.parse_native_log(data, DEVICE_ID+"wrong", NONCE)

    def test_old_or_repeated_log_scope_cannot_supply_execution_proof(self):
        data = log_bytes()
        for raw, nonce in ((data, "9999-1"), (data, "arbitrary"), (data+data, NONCE),
                (data.replace(b"CAT_GPU_SAFETY_BEGIN", b"OLD_BEGIN"), NONCE)):
            with self.subTest(nonce=nonce), self.assertRaises(RuntimeError):
                subject.parse_native_log(raw, DEVICE_ID, nonce)


class FixtureTests(unittest.TestCase):
    def test_actual_inherited_six_job_flow_uses_gpu_policy_wrappers_and_base_oracle(self):
        owner, prefs = fake_owner()
        owner.np, owner.cycles, owner.manager, owner.arrays, owner.state = np, None, None, {}, None
        owner.result = dict(references=dict(stock_combined=[]), candidate=[], render_policy_receipts=[])
        owner.at = lambda stage: None
        owner.apply = lambda state: setattr(owner, "state", state)
        owner.input_state = lambda state: {"state": state}
        def archive(label, values):
            owner.arrays[label] = {key: value.copy() for key, value in values.items()}
            return {}
        owner.archive = archive
        def stock(instance, index):
            return native_fields(subject.FILMS[index], owner.state).rgba, {}
        class Manager:
            def __init__(self, *args, stage, **kwargs): self.closed=False; self.count=0; self.stage=stage
            def __enter__(self): return self
            def __exit__(self, *args): self.close()
            def render(self):
                index=self.count; self.count+=1
                self.stage("readback.before_job", sequence=self.count)
                value=native_fields((owner.scene.render.resolution_x, owner.scene.render.resolution_y), owner.state)
                self.stage("readback.after_job", sequence=self.count, seconds=.01)
                return value, records()[index]
            def stats(self):
                result=stats()
                if self.closed: result.update(freed_outer_sessions=1, live_outer_session_handles=[])
                return result
            def close(self): self.closed=True; return dict(complete=True)
        base_module = sys.modules[subject.ReadbackFixture.__module__]
        with patch.object(subject.ReadbackFixture, "build"), \
                patch.object(subject.ReadbackFixture, "stock_combined_variable", stock), \
                patch.object(base_module, "CyclesReadback", Manager), redirect_stderr(io.StringIO()):
            owner.run()
        self.assertEqual([row["kind"] for row in owner.result["render_policy_receipts"]], ["stock"]*3+["direct"]*3)
        self.assertEqual(len(owner.result["comparisons"]), 3)
        self.assertTrue(owner.result["api_supported"])
        self.assertTrue(owner.result["raw_repeat"]["exact"])
        self.assertEqual([d.type for d in prefs.devices if d.use], ["OPTIX"])

    def test_build_selects_exact_one_optix_disables_cpu_and_sets_fixed_filter(self):
        owner, prefs = fake_owner()
        with patch.object(subject.ReadbackFixture, "build") as base: owner.build()
        base.assert_called_once()
        self.assertEqual(owner.scene.cycles.filter_width, .75)
        self.assertEqual(owner.scene.cycles.pixel_filter_type, "BLACKMAN_HARRIS")
        self.assertEqual([d.type for d in prefs.devices if d.use], ["OPTIX"])
        self.assertFalse(owner.result["gpu_selection"]["cpu_enabled"])
        with patch.object(subject.ReadbackFixture, "close") as close: owner.close()
        close.assert_called_once()
        self.assertEqual(prefs.compute_device_type, "CUDA")
        self.assertEqual([d.type for d in prefs.devices if d.use], ["CPU"])
        self.assertTrue(owner.result["gpu_preferences_restored"])

    def test_policy_refuses_cpu_fallback_sampling_filter_and_film_changes(self):
        owner, prefs = fake_owner()
        with patch.object(subject.ReadbackFixture, "build"): owner.build()
        for target, name, value in ((owner.scene.cycles, "samples", 32), (owner.scene.cycles, "device", "CPU"),
                (owner.scene.cycles, "use_adaptive_sampling", True), (owner.scene.cycles, "use_denoising", True),
                (owner.scene.cycles, "shading_system", True), (owner.scene.cycles, "filter_width", 1.5),
                (owner.scene.render, "use_motion_blur", True), (owner.scene.render, "resolution_x", 1024),
                (prefs.devices[0], "use", True)):
            old = getattr(target, name); setattr(target, name, value)
            with self.subTest(name=name), self.assertRaises(RuntimeError): owner.policy()
            setattr(target, name, old)

    def test_partial_selection_and_cleanup_failure_still_restore_backend(self):
        owner, prefs = fake_owner()
        prefs.get_devices = Mock(side_effect=RuntimeError("enumeration failed"))
        with patch.object(subject.ReadbackFixture, "build"), self.assertRaisesRegex(RuntimeError, "enumeration"):
            owner.build()
        with patch.object(subject.ReadbackFixture, "close", side_effect=RuntimeError("base cleanup failed")), \
                self.assertRaisesRegex(RuntimeError, "base cleanup"):
            owner.close()
        self.assertEqual(prefs.compute_device_type, "CUDA")

    def test_inventory_failure_preserves_base_cleanup_error_and_restores_backend(self):
        owner, prefs = fake_owner()
        with patch.object(subject.ReadbackFixture, "build"): owner.build()
        prefs.devices.append(NS(id="foreign", name="Other", type="CPU", use=False))
        with patch.object(subject.ReadbackFixture, "close", side_effect=RuntimeError("base cleanup failed")), \
                self.assertRaises(BaseExceptionGroup) as caught:
            owner.close()
        self.assertEqual(len(caught.exception.exceptions), 2)
        self.assertEqual(prefs.compute_device_type, "CUDA")

    def test_raw_ulp_difference_is_reported_separately_without_new_raw_bit_gate(self):
        owner = object.__new__(subject.GpuSafetyFixture)
        owner.np = np
        owner.log_nonce = NONCE
        first = np.ones((24, 32, 4), np.float32)
        last = first.copy(); last[0, 0, 0] = np.nextafter(last[0, 0, 0], np.float32(2))
        owner.arrays = {"direct_0": {"Combined": first}, "direct_2": {"Combined": last}}
        owner.result = {"render_policy_receipts": [dict(finished=True)]*6}
        with patch.object(subject.ReadbackFixture, "run") as inherited: owner.run()
        inherited.assert_called_once()
        self.assertFalse(owner.result["raw_repeat"]["exact"])
        self.assertEqual(owner.result["native_jobs"], 6)
        self.assertLess(owner.result["raw_repeat"]["fields"]["Combined"]["max_abs"], 1e-5)

    def test_scope_stays_explicitly_unqualified_for_production_graphics_and_supervisor_resources(self):
        owner = object.__new__(subject.GpuSafetyFixture)
        def inherited(*args): owner.result = {}
        with patch.object(subject.ReadbackFixture, "__init__", side_effect=inherited):
            owner.__init__(None, None, None, Path("unused"), unit=4096)
        self.assertEqual(owner.result["graphics_qualification"], "NOT_COVERED")
        self.assertEqual(owner.result["resource_qualification"], "PENDING_SUPERVISOR_READBACK")
        self.assertFalse(owner.result["gpu_execution_verified"])
        self.assertEqual(owner.result["fixed"]["jobs"], 6)
        self.assertEqual(sum(w*h for w, h in subject.FILMS)*2, 4608)

    def test_deadline_refuses_before_output_or_parent_publish(self):
        owner = object.__new__(subject.GpuSafetyFixture)
        owner.started = 0.
        with patch.object(subject.time, "monotonic", return_value=45.001), \
                patch.object(subject, "check_output") as output, patch.object(subject.ReadbackFixture, "at") as publish:
            with self.assertRaisesRegex(RuntimeError, "deadline"): owner.at("next")
            output.assert_not_called(); publish.assert_not_called()


class OutputTests(unittest.TestCase):
    def test_actual_cluster_rounding_and_owned_parent_logs_are_counted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); out = root/"numeric"; out.mkdir()
            (out/"a.npz").write_bytes(b"a")
            (root/"stderr.log").write_bytes(b"log")
            self.assertEqual(subject.output_allocation(out, 4096), 8192)
            self.assertEqual(subject.check_output(out, 4096), 8192)
            with self.assertRaisesRegex(RuntimeError, "8MiB"):
                subject.check_output(out, 4096, extra=subject.MAX_OUTPUT_BYTES)

    def test_nested_output_oversized_log_and_invalid_allocation_unit_refuse(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); out = root/"numeric"; out.mkdir()
            (out/"foreign").mkdir()
            with self.assertRaises(RuntimeError): subject.output_allocation(out, 4096)
            (out/"foreign").rmdir()
            (root/"stderr.log").write_bytes(b"x"*(subject.MAX_LOG_BYTES+1))
            with self.assertRaises(RuntimeError): subject.output_allocation(out, 4096)
            for unit in (0, -1, True, 2**20+1):
                with self.subTest(unit=unit), self.assertRaises(RuntimeError): subject.output_allocation(out, unit)


if __name__ == "__main__":
    unittest.main()
