"""Pure engine-boundary/evidence tests; no Blender, models or renderer launched."""
import ast
import importlib.util
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace as NS
import unittest
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("eevee_comparison_candidate", HERE / "eevee_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def scene():
    prop = NS(type="INT", is_readonly=False, hard_min=1, hard_max=4096)
    return NS(render=NS(engine="CYCLES"),
        cycles=NS(samples=64, use_denoising=False, use_adaptive_sampling=False),
        eevee=NS(taa_render_samples=17, use_raytracing=False, use_fast_gi=False,
                 bl_rna=NS(properties={"taa_render_samples": prop})))


def decode_png(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    position, chunks = 8, {}
    while position < len(data):
        length = struct.unpack(">I", data[position:position+4])[0]
        kind = data[position+4:position+8]
        value = data[position+8:position+8+length]
        crc = struct.unpack(">I", data[position+8+length:position+12+length])[0]
        assert crc == zlib.crc32(kind + value)
        chunks[kind] = value
        position += length + 12
    width, height = struct.unpack(">II", chunks[b"IHDR"][:8])
    rows = np.frombuffer(zlib.decompress(chunks[b"IDAT"]), np.uint8).reshape(height, width*4+1)
    assert np.all(rows[:, 0] == 0)
    return rows[:, 1:].reshape(height, width, 4)


class Capture:
    def __init__(self):
        self.s = scene()
        self.source_lights = [NS(hide_render=False), NS(hide_render=False)]
        self.tile_lights = {probe.CASE: [NS(hide_render=True), NS(hide_render=True)]}
        self.calls = []
        self.error_engine = None
        self.guard_error = None
        self.isolation_checks = 0

    def render(self, key, face, *, whole):
        self.calls.append((self.s.render.engine, key, face, whole))
        if self.s.render.engine == self.error_engine:
            raise RuntimeError("Native field coverage missing")
        rgba = np.full((2, 2, 4), .5, np.float32)
        depth, team = np.full((2, 2), 2, np.float32), np.full((2, 2), .25, np.float32)
        return b"synthetic packet", {"origin": [0, 0], "whole": whole}, (rgba, depth, team)

    def assert_render_isolation(self):
        self.isolation_checks += 1

    def verify(self):
        if self.guard_error:
            raise self.guard_error
        return {"original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged": True}


class EngineTests(unittest.TestCase):
    def test_output_scope_allows_owned_numeric_or_direct_review_child(self):
        with tempfile.TemporaryDirectory() as directory:
            root, reviews = Path(directory) / "repo", Path(directory) / "reviews"
            scratch = root / "_work/cataphract-full-variants-20261028/eevee-scratch"
            for out in (root / "_work/numeric-evidence", reviews / "byzantine-fast-export-review-01"):
                with self.subTest(out=out):
                    self.assertEqual(probe.validate_paths(out, scratch, root=root, review_root=reviews),
                                     (out.resolve(), scratch.resolve()))

    def test_output_scope_refuses_other_families_root_traversal_or_nested_review_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root, reviews = Path(directory) / "repo", Path(directory) / "reviews"
            scratch = root / "_work/cataphract-full-variants-20261028/eevee-scratch"
            invalid = (reviews, reviews / "other-project", reviews / "byzantine-fast-export-",
                       reviews / "byzantine-fast-export-good/child",
                       reviews / "byzantine-fast-export-good/../../elsewhere",
                       Path(directory) / "elsewhere", root / "_work")
            for out in invalid:
                with self.subTest(out=out), self.assertRaises(ValueError):
                    probe.validate_paths(out, scratch, root=root, review_root=reviews)

    def test_scratch_scope_and_output_separation_cannot_be_bypassed(self):
        with tempfile.TemporaryDirectory() as directory:
            root, reviews = Path(directory) / "repo", Path(directory) / "reviews"
            native = root / "_work/cataphract-full-variants-20261028"
            for out, scratch in ((root / "_work/numeric", native),
                                 (root / "_work/numeric", root / "scratch"),
                                 (native / "one", native / "one"),
                                 (native / "one", native / "one/child"),
                                 (native / "one/child", native / "one")):
                with self.subTest(out=out, scratch=scratch), self.assertRaises(ValueError):
                    probe.validate_paths(out, scratch, root=root, review_root=reviews)

    def test_cycles_is_read_only_beyond_explicit_engine_and_requires_original_settings(self):
        original = scene()
        before = vars(original.cycles).copy()
        row = probe.configure_engine(original, "CYCLES")
        self.assertEqual(vars(original.cycles), before)
        self.assertEqual(row["samples"], 64)
        for changed in ({"samples": 8}, {"use_denoising": True}, {"use_adaptive_sampling": True}):
            value = scene()
            value.cycles.__dict__.update(changed)
            with self.subTest(changed=changed), self.assertRaises(RuntimeError):
                probe.configure_engine(value, "CYCLES")

    def test_eevee_sets_only_supported_render_sample_count_no_lighting_guess(self):
        value = scene()
        row = probe.configure_engine(value, "BLENDER_EEVEE_NEXT")
        self.assertEqual(value.eevee.taa_render_samples, 64)
        self.assertFalse(value.eevee.use_raytracing)
        self.assertFalse(value.eevee.use_fast_gi)
        self.assertEqual(row["sample_property"], "Scene.eevee.taa_render_samples")
        self.assertEqual(row["inherited_eevee"], {"use_raytracing": False, "use_fast_gi": False})

    def test_missing_readonly_wrongtype_or_unrepresentable_sample_property_refuses(self):
        for changes in (None, {"is_readonly": True}, {"type": "FLOAT"}, {"hard_max": 32}):
            value = scene()
            if changes is None:
                value.eevee.bl_rna.properties.clear()
            else:
                value.eevee.bl_rna.properties["taa_render_samples"].__dict__.update(changes)
            with self.subTest(changes=changes), self.assertRaises(RuntimeError):
                probe.configure_engine(value, "BLENDER_EEVEE_NEXT")
        with self.assertRaises(ValueError):
            probe.configure_engine(scene(), "BLENDER_WORKBENCH")

    def test_actual_comparison_loop_records_two_full_actor_renders_and_restores_settings(self):
        capture, updates = Capture(), []
        bpy = NS(context=NS(view_layer=NS(update_render_passes=lambda: updates.append(True))))
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            result = probe.EngineComparison(capture, bpy, np, out).run()
            self.assertTrue(result["both_engines_rendered"])
            self.assertEqual(capture.calls, [(e, probe.CASE, 0, True) for e in probe.ENGINES])
            self.assertEqual(capture.s.render.engine, "CYCLES")
            self.assertEqual(capture.s.eevee.taa_render_samples, 17)
            self.assertEqual(len(updates), 2)
            self.assertEqual(capture.isolation_checks, 2)
            for engine in probe.ENGINES:
                with np.load(out / (engine + ".npz")) as values:
                    np.testing.assert_array_equal(values["depth"], np.full((2, 2), 2))
                    self.assertEqual(set(values.files), {"rgba", "depth", "team", "origin"})
                self.assertTrue((out / (engine + ".png")).exists())

    def test_eevee_native_field_failure_is_not_a_quality_or_render_pass(self):
        capture = Capture()
        capture.error_engine = "BLENDER_EEVEE_NEXT"
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            result = probe.EngineComparison(capture, NS(context=NS(view_layer=NS())), np, out).run()
            self.assertFalse(result["both_engines_rendered"])
            self.assertTrue(result["engines"][0]["rendered"])
            self.assertFalse(result["engines"][1]["rendered"])
            self.assertIn("Native field coverage", result["engines"][1]["error"])
            self.assertTrue((out / "BLENDER_EEVEE_NEXT_FAILED.log").exists())
            self.assertFalse((out / "BLENDER_EEVEE_NEXT.npz").exists())
            self.assertEqual(capture.s.render.engine, "CYCLES")

    def test_readonly_unsupported_property_does_not_mask_original_failure_evidence(self):
        class Readonly:
            bl_rna = NS(properties={"taa_render_samples":
                NS(type="INT", is_readonly=True, hard_min=1, hard_max=4096)})
            @property
            def taa_render_samples(self):
                return 17
            @taa_render_samples.setter
            def taa_render_samples(self, value):
                raise RuntimeError("Actual-style readonly property")
        capture = Capture()
        capture.s.eevee = Readonly()
        with tempfile.TemporaryDirectory() as directory:
            result = probe.EngineComparison(capture, NS(context=NS(view_layer=NS())), np, directory).run()
        self.assertFalse(result["both_engines_rendered"])
        self.assertEqual(result["restoration_errors"], [])
        self.assertIn("writable64-sample", result["engines"][1]["error"])
        self.assertEqual(capture.s.render.engine, "CYCLES")

    def test_missing_eevee_block_is_recorded_after_preserved_cycles_reference(self):
        capture = Capture()
        del capture.s.eevee
        with tempfile.TemporaryDirectory() as directory:
            result = probe.EngineComparison(capture, NS(context=NS(view_layer=NS())), np, directory).run()
        self.assertFalse(result["both_engines_rendered"])
        self.assertTrue(result["engines"][0]["rendered"])
        self.assertIn("AttributeError", result["engines"][1]["error"])
        self.assertEqual(result["restoration_errors"], [])

    def test_actual_restoration_failure_preserves_primary_error_and_is_reported(self):
        class BecomesReadonly:
            bl_rna = scene().eevee.bl_rna
            value, locked = 17, False
            @property
            def taa_render_samples(self):
                return self.value
            @taa_render_samples.setter
            def taa_render_samples(self, value):
                if self.locked:
                    raise RuntimeError("Samples became readonly")
                self.value = value
        capture = Capture()
        capture.s.eevee = BecomesReadonly()
        original_render = capture.render
        def render(*args, **kwargs):
            if capture.s.render.engine == "BLENDER_EEVEE_NEXT":
                capture.s.eevee.locked = True
                raise RuntimeError("Primary native fields failure")
            return original_render(*args, **kwargs)
        capture.render = render
        with tempfile.TemporaryDirectory() as directory:
            result = probe.EngineComparison(capture, NS(context=NS(view_layer=NS())), np, directory).run()
        self.assertIn("Primary native fields", result["engines"][1]["error"])
        self.assertEqual(len(result["restoration_errors"]), 1)
        self.assertIn("Samples became readonly", result["restoration_errors"][0])

    def test_failed_reference_stops_before_raster_comparison_and_guard_failure_remains_visible(self):
        capture = Capture()
        capture.error_engine, capture.guard_error = "CYCLES", RuntimeError("Source changed")
        with tempfile.TemporaryDirectory() as directory:
            result = probe.EngineComparison(capture, NS(context=NS(view_layer=NS())), np, directory).run()
        self.assertEqual(len(capture.calls), 1)
        self.assertFalse(result["both_engines_rendered"])
        self.assertIn("Source changed", result["source_guard_error"])

    def test_hidden_globals_or_visible_duplicate_lights_refuse_before_render(self):
        for change in ("global", "tile"):
            capture = Capture()
            (capture.source_lights[0] if change == "global" else capture.tile_lights[probe.CASE][0]).hide_render = change == "global"
            with tempfile.TemporaryDirectory() as directory:
                result = probe.EngineComparison(capture, NS(context=NS(view_layer=NS())), np, directory).run()
            self.assertFalse(result["both_engines_rendered"])
            self.assertEqual(capture.calls, [])

    def test_native_png_uses_linear_premultiplied_average_and_origin_aligned_samples(self):
        rgba = np.full((2, 2, 4), .25, np.float32)
        rgba[:, :, :3] = .125
        original = rgba.copy()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "native.png"
            row = probe.native_png(path, rgba, [0, 0], np)
            np.testing.assert_array_equal(decode_png(path), [[[188, 188, 188, 64]]])
            self.assertEqual(row["origin_native"], [0, 0])
            row = probe.native_png(path, np.ones((2, 2, 4), np.float32), [1, 1], np)
            np.testing.assert_array_equal(decode_png(path), np.full((2, 2, 4), [255, 255, 255, 64]))
            self.assertEqual(row["size"], [2, 2])
        np.testing.assert_array_equal(rgba, original)

    def test_module_import_is_light_and_hard_job_gate_precedes_asset_imports(self):
        tree = ast.parse((HERE / "eevee_probe.py").read_text(encoding="utf-8"))
        top = {alias.name.split(".")[0] for node in tree.body if isinstance(node, ast.Import)
               for alias in node.names}
        top |= {node.module.split(".")[0] for node in tree.body if isinstance(node, ast.ImportFrom)}
        self.assertTrue(top.isdisjoint({"bpy", "numpy", "selective", "snapshot", "buffers", "PIL"}))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        gate = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr)
                    and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name)
                    and n.value.func.id == "await_start")
        imports = [i for i, n in enumerate(main.body) if isinstance(n, (ast.Import, ast.ImportFrom))
                   and ((isinstance(n, ast.Import) and any(a.name in {"bpy", "numpy"} for a in n.names))
                        or (isinstance(n, ast.ImportFrom) and n.module == "selective"))]
        self.assertTrue(all(gate < position for position in imports))


if __name__ == "__main__":
    unittest.main()
