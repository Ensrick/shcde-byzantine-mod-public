"""Finite calibration algebra/import-boundary controls, not native render proof."""
import ast
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("aov_probe_candidate", HERE / "aov_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def arrays(color_weight=1., light_weight=1.):
    shape = (3, 4)
    def rgb(value):
        return np.full((*shape, 4), value, np.float32)
    return dict(rgba=np.concatenate([np.full((*shape, 3), .1, np.float32),
        np.full((*shape, 1), .4, np.float32)], axis=2),
        coverage=np.full(shape, .7, np.float32),
        diffuse_color=rgb(.3 * color_weight), diffuse_direct=rgb(.4 * light_weight),
        diffuse_indirect=rgb(.1 * light_weight), glossy_color=rgb(.2 * color_weight),
        glossy_direct=rgb(.3 * light_weight), glossy_indirect=rgb(.2 * light_weight))


class CalibrationTests(unittest.TestCase):
    def test_actual_slot_iteration_objects_need_only_path(self):
        class SlotFile:
            __slots__ = ("path",)
            def __init__(self):
                self.path = "unchanged"
        slots = [SlotFile() for _ in probe.PASS_NAMES]
        probe.assign_output_paths(NS(file_slots=slots), "fast_horse_Bay_")
        self.assertEqual([s.path for s in slots], ["fast_horse_Bay_" + n + "_" for n in probe.PASS_NAMES])
        self.assertTrue(all(not hasattr(s, "name") for s in slots))
        invalid = [SlotFile()]
        with self.assertRaisesRegex(RuntimeError, "slot count"):
            probe.assign_output_paths(NS(file_slots=invalid), "fast_horse_Bay_")
        self.assertEqual(invalid[0].path, "unchanged")

    def test_straight_measured_lobes_reconstruct_combined(self):
        rows = probe.calibrate(arrays(), np)
        self.assertEqual(len(rows), 9)
        self.assertEqual(rows[0]["color_association"], "straight")
        self.assertEqual(rows[0]["light_association"], "straight")
        self.assertLess(rows[0]["maximum_abs"], 2e-8)

    def test_distinct_coverage_and_alpha_associations_are_calibrated(self):
        rows = probe.calibrate(arrays(color_weight=.7, light_weight=.4), np)
        self.assertEqual(rows[0]["color_association"], "coverage_weighted")
        self.assertEqual(rows[0]["light_association"], "alpha_premultiplied")
        self.assertLess(rows[0]["maximum_abs"], 2e-8)

    def test_unmodeled_combined_contribution_remains_visible(self):
        data = arrays()
        data["rgba"][:, :, :3] += .02
        rows = probe.calibrate(data, np)
        self.assertGreater(rows[0]["maximum_abs"], .019)

    def test_module_has_no_top_level_blender_or_asset_import(self):
        tree = ast.parse((HERE / "aov_probe.py").read_text(encoding="utf-8"))
        top = {alias.name.split(".")[0] for node in tree.body if isinstance(node, ast.Import)
               for alias in node.names}
        top |= {node.module.split(".")[0] for node in tree.body if isinstance(node, ast.ImportFrom)}
        self.assertTrue(top.isdisjoint({"bpy", "numpy", "selective", "snapshot", "buffers", "transfer"}))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        gate = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr)
                    and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name)
                    and n.value.func.id == "await_start")
        bpy_import = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Import)
                          and any(a.name == "bpy" for a in n.names))
        self.assertLess(gate, bpy_import)

    def test_actual_material_signatures_pair_by_role_object_slot(self):
        a, b = NS(name="actualBay"), NS(name="actualWhite")
        capture = NS(material=lambda m: m, cases={
            "horse_Bay": dict(role="horse", objects={"body"}, groups={"body": "horse"}, slots={"body": [a]}),
            "horse_White": dict(role="horse", objects={"body"}, groups={"body": "horse"}, slots={"body": [b]}),
        })
        materials = {"actualBay": dict(signature=dict(albedo="a", closure="same", issues=[])),
                     "actualWhite": dict(signature=dict(albedo="b", closure="same", issues=[]))}
        roles, decisions = probe.classify_roles(capture, materials)
        self.assertEqual(roles["horse_Bay"]["body"], ["actualBay"])
        self.assertEqual(decisions[0]["mode"], "diffuse_transfer_pilot")
        materials["actualWhite"]["signature"]["closure"] = "different_specular"
        self.assertEqual(probe.classify_roles(capture, materials)[1][0]["mode"], "separate_context")


if __name__ == "__main__":
    unittest.main()
