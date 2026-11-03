"""Pure numeric/actual-control tests; fake render only, no Blender launched."""
import ast
import copy
import importlib.util
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace as NS
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("native_scale_candidate", HERE/"native_scale_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def fields(role, scale):
    rgba = np.zeros((scale, scale, 4), np.float32)
    team = np.zeros((scale, scale), np.float32)
    depth = np.full((scale, scale), 1 if role == "core" else 2, np.float32)
    if scale == 2:
        if role in ("whole", "core"):
            rgba[:, 0, 0], rgba[:, 0, 3], team[:, 0] = 1, 1, 1
        if role in ("whole", "horse"):
            rgba[:, 1, 2], rgba[:, 1, 3] = 1, 1
    elif role == "whole":
        rgba[:] = [.5, 0, .5, 1]
        team[:] = .5
    elif role in ("core", "horse"):
        rgba[:, :, 0 if role == "core" else 2] = .5
        rgba[:, :, 3] = .5
        if role == "core":
            team[:] = .5
    return dict(rgba=rgba, depth=depth, team=team, origin=(0, 0))


class Capture:
    def __init__(self):
        self.cfg = dict(px_per_m=114.74, canvas=dict(width=4, height=4, pivot_px=[2, 2]))
        self.native_cfg = dict(px_per_m=57.37, canvas=dict(width=2, height=2, pivot_px=[1, 1]))
        self.cam = NS(W=4, H=4, px=2, py=2, ppm=114.74, pivot_check=[2., 2.],
                      cam=NS(data=NS(ortho_scale=4/114.74),
                             matrix_world=((1., 0., 0., 0.), (0., 1., 0., 0.),
                                           (0., 0., 1., 0.), (0., 0., 0., 1.))),
                      physical_location=[0., -30., 20.])
        self.cam.info = lambda: dict(canvas=[self.cam.W, self.cam.H], px_per_m=self.cam.ppm)
        self.s = NS(render=NS(**dict(resolution_x=4, resolution_y=4, use_border=False,
            use_crop_to_border=False, border_min_x=0., border_max_x=1., border_min_y=0., border_max_y=1.)))
        base = dict(objects={"rider", "horse", "shield"}, groups=dict(rider="core", horse="horse", shield="shield"),
                    slots={"rider": [object()], "horse": [object()], "shield": [object()]},
                    role="core", advance=lambda frame: None)
        self.cases = {probe.CASE: base}
        self.source_lights = [NS(hide_render=False), NS(hide_render=False)]
        self.tile_lights = {probe.CASE: [NS(hide_render=True), NS(hide_render=True)]}
        self.calls, self.fail = [], None

    def render(self, key, face, *, whole):
        base, case = self.cases[probe.CASE], self.cases[key]
        for field in ("objects", "groups", "slots", "advance"):
            assert case[field] is base[field]
        scale = self.cam.W // 2
        role = "whole" if whole else case["role"]
        self.calls.append((scale, role, face, whole))
        if (scale, role) == self.fail:
            raise RuntimeError("Synthetic extraction failure")
        row = fields(role, scale)
        return b"DISCARDED_SYNTHETIC_PACKET", {"origin": [0, 0]}, (row["rgba"], row["depth"], row["team"])

    def assert_render_isolation(self):
        pass

    def verify(self):
        return dict(original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged=True)


class NativeScaleTests(unittest.TestCase):
    def test_float32_rna_readback_is_not_mistaken_for_physical_camera_motion(self):
        cap = Capture()
        cap.native_cfg["canvas"] = dict(width=384, height=384, pivot_px=[192, 144])
        cap.cam.W, cap.cam.H, cap.cam.px, cap.cam.py = 768, 768, 384, 288
        ratio = cap.cam.W/cap.cam.ppm
        rna = struct.unpack("<f", struct.pack("<f", ratio))[0]
        cap.cam.cam.data.ortho_scale = rna
        self.assertGreater(abs(ratio-rna), 1e-9)  # Exercise the actual precision mismatch.
        scope = probe.PixelScale(cap)
        before = cap.cam.cam.matrix_world
        scope.set(2)
        scope.set(1)
        self.assertEqual(cap.cam.W/cap.cam.ppm, ratio)
        self.assertEqual(cap.cam.cam.data.ortho_scale, rna)
        self.assertEqual(cap.cam.cam.matrix_world, before)
        scope.restore()

    def test_camera_pixel_retune_preserves_physical_scale_and_restores_all_changed_fields(self):
        cap = Capture()
        original = copy.deepcopy(cap.cfg), copy.deepcopy(vars(cap.s.render))
        physical = cap.cam.cam.data.ortho_scale, cap.cam.physical_location[:]
        scope = probe.PixelScale(cap)
        scope.set(1)
        self.assertEqual((cap.cam.W, cap.cam.H, cap.cam.px, cap.cam.py, cap.cam.ppm), (2, 2, 1, 1, 57.37))
        self.assertEqual(cap.cam.pivot_check, [1., 1.])
        self.assertEqual((cap.cam.cam.data.ortho_scale, cap.cam.physical_location), physical)
        scope.restore()
        self.assertEqual((cap.cfg, vars(cap.s.render)), original)
        self.assertEqual((cap.cam.W, cap.cam.H, cap.cam.ppm), (4, 4, 114.74))

    def test_actual_physical_ortho_or_matrix_motion_is_still_rejected(self):
        for target in ("ortho", "matrix"):
            cap = Capture()
            scope = probe.PixelScale(cap)
            if target == "ortho":
                cap.cam.cam.data.ortho_scale += 1e-4
            else:
                cap.cam.cam.matrix_world = ((1., 0., 0., .0001), *cap.cam.cam.matrix_world[1:])
            with self.subTest(target=target), self.assertRaisesRegex(RuntimeError, "Physical camera changed"):
                scope.set(1)
            self.assertEqual(cap.cam.W, 4)

    def test_changed_python_pixel_framing_is_not_accepted_as_rna_rounding(self):
        cap = Capture()
        scope = probe.PixelScale(cap)
        cap.native_cfg["px_per_m"] *= 1.001
        with self.assertRaisesRegex(RuntimeError, "changed Python framing ratio"):
            scope.set(1)
        scope.restore()
        self.assertEqual(cap.cam.W, 4)

    def test_two_adjacent_partial_roles_expose_real_composition_coverage_loss_at1x(self):
        composed, alpha = probe.compose([fields(role, 1) for role in probe.ROLES], 1, 1, np)
        whole = probe.field_canvas(fields("whole", 1), 1, 1, np)[0]
        report = probe.contact_metrics(whole, composed, alpha, np)
        self.assertEqual(composed[0, 0, 3], .75)
        self.assertEqual(report["maximum_alpha_error"], .25)
        self.assertEqual(report["maximum_alpha_byte_difference"], 64)
        self.assertEqual(report["opaque_reference_holes"], 1)
        self.assertGreater(report["maximum_contact_team_mask_error"], .16)

    def test2x_subpixels_keep_disjoint_opaque_roles_exact_before_native_average(self):
        composed, alpha = probe.compose([fields(role, 2) for role in probe.ROLES], 2, 2, np)
        whole = probe.field_canvas(fields("whole", 2), 2, 2, np)[0]
        np.testing.assert_array_equal(composed, whole)
        native = probe.native_grid(composed, 2, np)
        np.testing.assert_array_equal(native[0, 0], [.5, 0, .5, 1., .5])
        self.assertEqual(probe.native_grid(alpha[0], 2, np)[0, 0], .5)

    def test_equal_depth_uses_stable_original_role_tie_order(self):
        records = [fields(role, 1) for role in probe.ROLES]
        records[1]["depth"][:] = 1
        composed, _ = probe.compose(records, 1, 1, np)
        np.testing.assert_array_equal(composed[0, 0, :4], [.25, 0, .5, .75])

    def test_actual_control_runs_exact8_views_saves_npz_only_and_restores_case_and_camera(self):
        cap = Capture()
        original_cases, original_config = cap.cases.copy(), copy.deepcopy(cap.cfg)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            result = probe.NativeScaleComparison(cap, np, out).run()
            self.assertTrue(result["complete"], result)
            self.assertEqual(cap.calls, [(scale, role, 0, role == "whole")
                for scale in (2, 1) for role in ("whole", *probe.ROLES)])
            self.assertEqual(set(p.suffix for p in out.iterdir()), {".npz"})
            self.assertEqual(len(list(out.iterdir())), 9)
            self.assertEqual(result["scales"]["1"]["opaque_reference_holes"], 1)
            self.assertEqual(result["scales"]["2"]["maximum_alpha_error"], 0)
            with np.load(out/"scale1_core.npz") as raw:
                self.assertEqual(set(raw.files), {"rgba", "depth", "team", "origin"})
        self.assertEqual(cap.cases, original_cases)
        self.assertEqual(cap.cfg, original_config)
        self.assertEqual(cap.cam.W, 4)

    def test_failed_native_extraction_preserves_successful_numeric_evidence_and_restores_state(self):
        cap = Capture()
        cap.fail = (1, "horse")
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            result = probe.NativeScaleComparison(cap, np, out).run()
            self.assertFalse(result["complete"])
            self.assertEqual(len(result["renders"]), 6)
            self.assertTrue((out/"FAILED.log").exists())
            self.assertTrue((out/"scale1_core.npz").exists())
        self.assertEqual(list(cap.cases), [probe.CASE])
        self.assertEqual(cap.cam.W, 4)

    def test_wrong_geometry_group_and_field_bounds_are_not_silently_repaired(self):
        cap = Capture()
        cap.cases[probe.CASE]["groups"]["shield"] = "core"
        with tempfile.TemporaryDirectory() as directory:
            result = probe.NativeScaleComparison(cap, np, directory).run()
        self.assertFalse(result["complete"])
        self.assertEqual(cap.calls, [])
        self.assertEqual(list(cap.cases), [probe.CASE])
        bad = fields("whole", 1)
        bad["origin"] = (1, 1)
        with self.assertRaises(ValueError):
            probe.field_canvas(bad, 1, 1, np)

    def test_start_handshake_precedes_all_array_and_asset_imports(self):
        tree = ast.parse((HERE/"native_scale_probe.py").read_text(encoding="utf-8"))
        top = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}
        top |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom)}
        self.assertTrue(top.isdisjoint({"bpy", "numpy", "selective", "snapshot"}))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        gate = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                    and isinstance(n.value.func, ast.Name) and n.value.func.id == "await_start")
        heavy = [i for i, n in enumerate(main.body) if isinstance(n, ast.Import)
                 and any(a.name == "numpy" for a in n.names)]
        heavy += [i for i, n in enumerate(main.body) if isinstance(n, ast.ImportFrom) and n.module == "selective"]
        self.assertTrue(all(gate < i for i in heavy))


if __name__ == "__main__":
    unittest.main()
