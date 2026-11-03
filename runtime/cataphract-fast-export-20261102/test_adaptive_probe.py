"""Numeric/statistical controls and fake RNA/native-render boundary; no Blender."""
import ast
import copy
import importlib.util
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("adaptive_candidate", HERE/"adaptive_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
from native_scale_probe import PixelScale, field_canvas
from test_native_scale_probe import Capture as CameraCapture


class Cycles:
    def __init__(self):
        self.samples, self.use_adaptive_sampling = 64, False
        self.adaptive_min_samples, self.adaptive_threshold = 0, .01
        self.seed, self.use_animated_seed, self.use_denoising = 17, False, False
        self.time_limit, self.pixel_filter_type, self.filter_width = 0., "BLACKMAN_HARRIS", 1.5
        self.round_threshold, self.ignore_samples = True, False
        props = {}
        for name in probe.SAMPLING:
            value = getattr(self, name)
            kind = "BOOLEAN" if type(value) is bool else "INT" if type(value) is int else "FLOAT"
            props[name] = NS(type=kind, is_readonly=False, hard_min=0, hard_max=4096 if kind == "INT" else 1)
        self.bl_rna = NS(properties=props)

    def __setattr__(self, name, value):
        if name == "samples" and getattr(self, "ignore_samples", False):
            return
        if name == "adaptive_threshold" and getattr(self, "round_threshold", False):
            value = struct.unpack("<f", struct.pack("<f", value))[0]
        super().__setattr__(name, value)


class Capture(CameraCapture):
    def __init__(self):
        super().__init__()
        self.s.cycles = Cycles()
        self.s.render.engine = "CYCLES"
        self.s.render.film_transparent = True
        self.s.render.resolution_percentage = 100
        self.fail_sample, self.corrupt_seed, self.fail_guard = None, False, False

    def render(self, key, face, *, whole):
        c = self.s.cycles
        self.calls.append((key, face, whole, self.cam.W, c.samples,
                           c.use_adaptive_sampling, c.adaptive_min_samples, c.adaptive_threshold))
        if c.samples == self.fail_sample:
            raise RuntimeError("Synthetic native failure")
        if self.corrupt_seed:
            c.seed += 1
        rgba = np.array([[[.5 if c.samples == 1024 else .625, .25, .125, 1.]]], np.float32)
        return b"DISCARDED_PACKET", dict(origin=[0, 0]), (rgba, np.ones((1, 1), np.float32),
                                                            np.full((1, 1), .5, np.float32))

    def verify(self):
        if self.fail_guard:
            raise RuntimeError("Source guard failed")
        return super().verify()


class AdaptiveProbeTests(unittest.TestCase):
    def test_rna_compatibility_readback_and_exact_restoration(self):
        cap = Capture()
        # Represent original RNA exactly as a prior Blender float32 readback.
        cap.s.cycles.adaptive_threshold = .01
        scope = probe.SamplingScope(cap.s)
        original, protected = scope.read(), copy.deepcopy(scope.fixed)
        actual = scope.configure(dict(probe.MODES[1][1]))
        self.assertEqual(actual["adaptive_threshold"], struct.unpack("<f", struct.pack("<f", .001))[0])
        self.assertEqual((actual["samples"], actual["adaptive_min_samples"]), (64, 8))
        scope.restore()
        self.assertEqual(scope.read(), original)
        self.assertEqual(scope.invariants(), protected)

    def test_missing_readonly_or_restricted_rna_fails_before_sampling_write(self):
        for defect in ("missing", "readonly", "range"):
            cap = Capture()
            scope = probe.SamplingScope(cap.s)
            prop = cap.s.cycles.bl_rna.properties["samples"]
            if defect == "missing":
                del cap.s.cycles.bl_rna.properties["samples"]
            elif defect == "readonly":
                prop.is_readonly = True
            else:
                prop.hard_max = 64
            with self.subTest(defect=defect), self.assertRaisesRegex(RuntimeError, "RNA incompatible"):
                scope.configure(dict(samples=1024))
            self.assertEqual(cap.s.cycles.samples, 64)

    def test_ignored_sample_request_or_external_seed_change_is_detected(self):
        cap = Capture()
        scope = probe.SamplingScope(cap.s)
        cap.s.cycles.ignore_samples = True
        with self.assertRaisesRegex(RuntimeError, "RNA readback differs"):
            scope.configure(dict(samples=1024))
        cap.s.cycles.seed += 1
        with self.assertRaisesRegex(RuntimeError, "Film/seed"):
            scope.configure({})

    def test_existing_time_limit_denoise_or_adaptive_is_not_silently_overridden(self):
        for field, value in (("time_limit", 1.), ("use_denoising", True), ("use_adaptive_sampling", True)):
            cap = Capture()
            setattr(cap.s.cycles, field, value)
            with self.subTest(field=field), self.assertRaisesRegex(RuntimeError, "Original fixed64"):
                probe.SamplingScope(cap.s)
            self.assertEqual(getattr(cap.s.cycles, field), value)

    def test_metrics_distinguish_bias_spatial_residual_and_reference_highlights(self):
        ref = np.zeros((3, 3, 5), np.float32)
        ref[:, :, :3], ref[:, :, 3], ref[:, :, 4] = .5, 1, .25
        ref[0, 0, :3] = 2.  # Linear HDR highlights remain unclipped.
        candidate = ref.copy()
        candidate[:, :, :3] += .125
        z = np.ones((3, 3), np.float32)
        result = probe.quality_metrics(candidate, ref, z, z, np)
        self.assertEqual(result["rgb"]["opaque"]["premultiplied"]["mse"], .125**2)
        self.assertEqual(result["rgb"]["opaque"]["unpremultiplied"]["signed_bias"], .125)
        self.assertEqual(result["rgb"]["reference_highlights"]["premultiplied"]["pixels"], 1)
        self.assertEqual(result["spatial_residual_neighbor_difference"]["vertical"]["mse"], 0)
        candidate[1, 1, 0] += .5
        rough = probe.quality_metrics(candidate, ref, z, z, np)
        self.assertGreater(rough["spatial_residual_neighbor_difference"]["horizontal"]["mse"], 0)
        self.assertGreater(rough["rgb"]["covered"]["premultiplied"]["absolute_p99"], .125)

    def test_alpha_and_team_errors_are_measured_separately_from_straight_rgb(self):
        ref = np.array([[[.25, 0., 0., .5, .25]]], np.float32)
        candidate = np.array([[[.125, 0., 0., .25, .0625]]], np.float32)
        z = np.ones((1, 1), np.float32)
        result = probe.quality_metrics(candidate, ref, z, z, np)
        self.assertEqual(result["rgb"]["edges"]["unpremultiplied"]["mse"], 0)
        self.assertEqual(result["alpha"]["mse"], .25**2)
        self.assertEqual(result["team_unpremultiplied"]["maximum_absolute"], .25)
        self.assertEqual(result["rgb"]["opaque"]["premultiplied"]["mse"], None)
        self.assertEqual(result["changed_alpha_bytes"], 1)

    def test_nonfinite_fields_do_not_produce_nan_json_or_false_quality_numbers(self):
        values = np.zeros((1, 1, 5), np.float32)
        z = np.full((1, 1), np.inf, np.float32)
        blank = probe.quality_metrics(values, values, z, z, np)
        self.assertEqual(blank["depth_metres"]["values"], 0)
        values[0, 0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "Finite, aligned"):
            probe.quality_metrics(values, values, z, z, np)

    def test_actual_control_four_modes_one_native_view_raw_only_and_full_restore(self):
        cap = Capture()
        cap.s.cycles.adaptive_threshold = .01
        original = copy.deepcopy(cap.cfg), copy.deepcopy(vars(cap.s.render)), probe.SamplingScope(cap.s).read()
        with tempfile.TemporaryDirectory() as directory:
            result = probe.AdaptiveComparison(cap, np, directory, PixelScale, field_canvas).run()
            self.assertTrue(result["complete"], result)
            self.assertEqual([(call[4], call[5], call[6]) for call in cap.calls],
                             [(64, False, 0), (64, True, 8), (128, True, 16), (1024, False, 0)])
            self.assertTrue(all(call[:4] == (probe.CASE, 0, True, 2) for call in cap.calls))
            self.assertEqual(set(result["comparisons"]), {"fixed64", "adaptive64", "adaptive128"})
            self.assertEqual({p.suffix for p in Path(directory).iterdir()}, {".npz"})
            self.assertEqual(len(list(Path(directory).iterdir())), 4)
            with np.load(Path(directory)/"reference1024.npz") as raw:
                self.assertEqual(set(raw.files), {"rgba", "depth", "team", "origin"})
                self.assertEqual(raw["rgba"][0, 0, 0], .5)
        self.assertEqual((cap.cfg, vars(cap.s.render), probe.SamplingScope(cap.s).read()), original)
        self.assertEqual((cap.cam.W, cap.cam.H), (4, 4))

    def test_failed_render_preserves_completed_archives_and_restores_sampling_camera(self):
        cap = Capture()
        cap.s.cycles.adaptive_threshold = .01
        cap.fail_sample = 128
        original = probe.SamplingScope(cap.s).read()
        with tempfile.TemporaryDirectory() as directory:
            result = probe.AdaptiveComparison(cap, np, directory, PixelScale, field_canvas).run()
            self.assertFalse(result["complete"])
            self.assertEqual(len(result["renders"]), 2)
            self.assertTrue((Path(directory)/"FAILED.log").exists())
            self.assertTrue((Path(directory)/"adaptive64.npz").exists())
        self.assertEqual(probe.SamplingScope(cap.s).read(), original)
        self.assertEqual(cap.cam.W, 4)

    def test_unexpected_seed_change_or_failed_source_guard_never_reports_complete(self):
        for fault in ("corrupt_seed", "fail_guard"):
            cap = Capture()
            cap.s.cycles.adaptive_threshold = .01
            setattr(cap, fault, True)
            with tempfile.TemporaryDirectory() as directory:
                result = probe.AdaptiveComparison(cap, np, directory, PixelScale, field_canvas).run()
            with self.subTest(fault=fault):
                self.assertFalse(result["complete"])
                self.assertEqual(cap.s.cycles.samples, 64)
                self.assertEqual(cap.cam.W, 4)

    def test_hard_job_gate_precedes_blender_arrays_and_source_imports(self):
        tree = ast.parse((HERE/"adaptive_probe.py").read_text(encoding="utf-8"))
        heavy = {"bpy", "numpy", "selective", "native_scale_probe"}
        top = {n.module for n in tree.body if isinstance(n, ast.ImportFrom)}
        top |= {a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names}
        self.assertTrue(top.isdisjoint(heavy))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        gate = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                    and isinstance(n.value.func, ast.Name) and n.value.func.id == "await_start")
        imports = [i for i, n in enumerate(main.body) if
                   isinstance(n, ast.ImportFrom) and n.module in heavy
                   or isinstance(n, ast.Import) and any(a.name in heavy for a in n.names)]
        self.assertTrue(imports)
        self.assertTrue(all(gate < i for i in imports))


if __name__ == "__main__":
    unittest.main()
