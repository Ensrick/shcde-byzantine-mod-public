"""Codec/observer lifetime and exact field/packet controls; no Blender launch."""
import ast
import copy
import importlib.util
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("exr_probe_candidate", HERE/"exr_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def capture():
    fmt = lambda mode: NS(file_format="OPEN_EXR", color_depth="32", color_mode=mode, exr_codec="ZIP")
    return NS(out=NS(format=fmt("RGBA")), fields=NS(format=fmt("BW")))


def packet(depth=30000, alpha=1.):
    pixels = np.zeros((2, 2, 6), dtype="<u2")
    fields = np.array([.5, .25, .125, alpha, .25], dtype="<f2").view("<u2")
    pixels[:, :, :5], pixels[:, :, 5] = fields, depth
    compressor = zlib.compressobj(6, zlib.DEFLATED, -15)
    return struct.pack("<4s6H", b"CLY1", 2, 2, 100, 100, 2, 0)+compressor.compress(pixels.tobytes())+compressor.flush()


class CodecTests(unittest.TestCase):
    def test_only_codecs_change_and_restore_after_success_and_failure(self):
        for fail in (False, True):
            c = capture()
            before = copy.deepcopy(c)
            try:
                with probe.codec_scope(c, "NONE"):
                    self.assertEqual((c.out.format.exr_codec, c.fields.format.exr_codec), ("NONE", "NONE"))
                    self.assertEqual(c.out.format.color_depth, "32")
                    if fail:
                        raise ValueError("injected render failure")
            except ValueError:
                self.assertTrue(fail)
            self.assertEqual(c, before)

    def test_format_refuses_before_mutating_any_codec(self):
        c = capture()
        c.fields.format.color_depth = "16"
        with self.assertRaisesRegex(RuntimeError, "EXR node"):
            with probe.codec_scope(c, "NONE"):
                self.fail("invalid format entered")
        self.assertEqual(c.out.format.exr_codec, "ZIP")
        with self.assertRaises(ValueError):
            with probe.codec_scope(capture(), "DWAA"):
                pass

    def test_actual_hard_budget_is_at_most_five_point_five_gib(self):
        probe.validate_budget(dict(jobCommitLimitBytes=11*2**29))
        for invalid in (6*2**30, 0, True, 5.5*2**30, None):
            with self.subTest(invalid=invalid), self.assertRaises(RuntimeError):
                probe.validate_budget(dict(jobCommitLimitBytes=invalid))


class ObserverTests(unittest.TestCase):
    def test_native_images_and_call_arguments_forward_and_restore(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"current_rgba_0096.exr"
            path.write_bytes(b"EXR bytes")
            image, calls = object(), []
            def load(*args, **kwargs):
                calls.append((args, kwargs))
                return image
            images = NS(load=load, remove=lambda value: calls.append(value))
            real = NS(data=NS(images=images), context=object())
            module = NS(bpy=real)
            try:
                with probe.NativeReadObserver(module, real, Path(directory)) as observer:
                    self.assertIs(module.bpy.context, real.context)
                    self.assertIs(module.bpy.data.images.load(str(path), check_existing=False), image)
                    module.bpy.data.images.remove(image)
                    self.assertEqual(observer.rows[0]["bytes"], 9)
                    raise ValueError("injected failure")
            except ValueError:
                pass
            self.assertIs(module.bpy, real)
            self.assertIs(real.data.images, images)
            self.assertEqual(calls, [((str(path),), {"check_existing": False}), image])

    def test_preexisting_wrapper_and_unowned_paths_refuse(self):
        real = NS(data=NS(images=NS(load=lambda *a, **k: self.fail("unowned load"))))
        with self.assertRaisesRegex(RuntimeError, "already wrapped"):
            with probe.NativeReadObserver(NS(bpy=object()), real, Path("scratch")):
                pass
        with probe.NativeReadObserver(NS(bpy=real), real, Path("scratch")) as observer:
            with self.assertRaisesRegex(RuntimeError, "escaped"):
                observer.load("outside/current_rgba_0096.exr")


class FieldTests(unittest.TestCase):
    def arrays(self):
        rgba = np.zeros((2, 2, 4), np.float32)
        rgba[0, 0] = [.5, .25, .125, 1]
        depth = np.full((2, 2), np.inf, np.float32)
        depth[0, 0] = 30.
        return rgba, depth, np.zeros((2, 2), np.float32)

    def test_float_bit_identity_detects_signed_zero_and_depth_infinity_pattern(self):
        arrays = self.arrays()
        self.assertTrue(probe.raw_comparison(arrays, arrays)["all_float_bits_exact"])
        other = tuple(a.copy() for a in arrays)
        other[0][1, 1, 0] = -0.
        other[1][1, 1] = 30.
        result = probe.raw_comparison(arrays, other)
        self.assertEqual(result["rgba"]["bitwise_changed_values"], 1)
        self.assertEqual(result["rgba"]["finite_numeric_changed_values"], 0)
        self.assertEqual(result["depth"]["nonfinite_pattern_changes"], 1)
        self.assertFalse(result["all_float_bits_exact"])

    def test_packet_native_half_and_millimetre_bits_are_independent_of_raw_fields(self):
        run = dict(arrays=self.arrays(), packet=packet())
        self.assertTrue(probe.compare_trials(run, run)["encoded_packet_exact"])
        other = dict(arrays=self.arrays(), packet=packet(depth=30001))
        result = probe.compare_trials(run, other)
        self.assertTrue(result["raw"]["all_float_bits_exact"])
        self.assertEqual(result["native_half_bits_changed"]["depth_mm"], 4)
        self.assertEqual(result["native_half_bits_changed"]["alpha"], 0)

    def test_packet_extent_and_bounded_decoder_reject_malformed_data(self):
        data = bytearray(packet())
        struct.pack_into("<H", data, 8, 768)
        with self.assertRaises(ValueError):
            probe.packet_fields(bytes(data))
        with self.assertRaises(ValueError):
            probe.packet_fields(packet()+b"trailing")


class IntegrationControls(unittest.TestCase):
    def test_finite_trial_calls_original_render_in_exact_codec_order(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            c = capture()
            c.scratch = out
            c.restore_single = lambda: None
            real = NS(data=NS(images=NS()))
            module = NS(bpy=real)
            calls = []
            class Native:
                @staticmethod
                def render(value, key, face):
                    calls.append((key, face, value.out.format.exr_codec, value.fields.format.exr_codec))
                    # Exercise actual observer path without a Blender boundary.
                    module.bpy.data.images.load("unused")
                    return packet(), dict(native=True), FieldTests().arrays()
            def observed(self, *args, **kwargs):
                self.rows.extend(dict(file="current_"+n+"_0096.exr", bytes=10, load_seconds=0.)
                                 for n in ("rgba", "z", "zaid", "team", "weight"))
            with patch.object(probe, "validate_native"), patch.object(probe, "fixed_state", return_value={"same": True}), \
                    patch.object(probe.NativeReadObserver, "load", observed):
                rows, comparisons = probe.render_trials(c, Native, module, real, out)
            self.assertEqual(calls, [("horse_Bay", 0, codec, codec) for codec in probe.CODECS])
            self.assertEqual(len(list(out.glob("*.npz"))), 4)
            self.assertEqual(len(list(out.glob("*.cly"))), 4)
            self.assertEqual(len(comparisons), 6)
            self.assertTrue(all(row["raw"]["all_float_bits_exact"] for row in comparisons.values()))
            self.assertEqual([row["cold"] for row in rows], [True, False, False, False])
            self.assertEqual(c.out.format.exr_codec, "ZIP")
            self.assertIs(module.bpy, real)

    def test_committed_helpers_detect_working_tree_drift(self):
        relative = "runtime/cataphract-fast-export-20261102/exr_probe.py"
        canonical = (HERE/"exr_probe.py").read_bytes().replace(b"\r\n", b"\n")
        with patch.object(probe, "HELPERS", (relative,)), patch.object(probe.subprocess, "check_output", return_value=canonical):
            self.assertIn(relative, probe.committed_helpers("a"*40))
        with patch.object(probe, "HELPERS", (relative,)), patch.object(probe.subprocess, "check_output", return_value=b"other"):
            with self.assertRaisesRegex(RuntimeError, "Uncommitted"):
                probe.committed_helpers("a"*40)

    def test_native_imports_follow_real_job_and_committed_source_gates(self):
        tree = ast.parse((HERE/"exr_probe.py").read_text())
        top = {n.module for n in tree.body if isinstance(n, ast.ImportFrom)}
        top |= {a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names}
        self.assertTrue(top.isdisjoint({"bpy", "numpy", "selective", "source_refs"}))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        native = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Import) and any(a.name == "bpy" for a in n.names))
        for required in ("await_start", "validate_budget", "committed_helpers"):
            gates = [i for i, n in enumerate(main.body) if isinstance(n, (ast.Expr, ast.Assign))
                     and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and n.value.func.id == required]
            self.assertEqual(len(gates), 2 if required == "committed_helpers" else 1)
            self.assertLess(gates[0], native)


if __name__ == "__main__":
    unittest.main()
