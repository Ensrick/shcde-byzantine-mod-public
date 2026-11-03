"""Controlled numeric/source boundaries, not native actor evidence."""
from copy import deepcopy
import json
from types import SimpleNamespace as NS
import unittest

import numpy as np

from actor_field_diagnostics import ActorFieldHistory, TARGET


def scene(source=None):
    source = source if source is not None else np.array([[0., 1.], [2., 3.]], np.float32)
    def mesh(uv):
        return dict(**{"uv:Fitted_armor_lamellae": ("CORNER", "FLOAT2", uv)},
            **{"attr:sprite_team": ("FACE", "FLOAT", np.array([[1.]], np.float32))})
    cap = NS(clones={TARGET: NS(data=mesh(source)), "unrelated": NS(data=None)})
    records = {"first": NS(logical_assignments=((TARGET, (101,)),), prototype=NS(data=mesh(source.copy()))),
        "second": NS(logical_assignments=((TARGET, (202,)),), prototype=NS(data=mesh(source.copy()))),
        "ignored": NS(logical_assignments=(("unrelated", (303,)),), prototype=NS(data=None))}
    return cap, records


class Tests(unittest.TestCase):
    def test_detached_immutable_history_deduplicates_two_distinct_material_variants(self):
        cap, records = scene();history = ActorFieldHistory(np, lambda mesh: mesh)
        first = history.capture("first96", cap, records)
        self.assertEqual(history.retained_bytes, 20)
        self.assertEqual([row["materials"] for row in first["rows"]], [[], [101], [202]])
        original_sha = first["rows"][0]["fields"]["uv:Fitted_armor_lamellae"]["sha256"]
        cap.clones[TARGET].data["uv:Fitted_armor_lamellae"][2][0, 0] = 7
        self.assertEqual(history.receipt()["captures"][0]["rows"][0]["fields"]["uv:Fitted_armor_lamellae"]["sha256"], original_sha)
        for values in history._blobs.values():
            with self.assertRaises(ValueError): values.setflags(write=True)
        history.capture("last96", cap, records)
        result = history.compare("last96", "first96")
        self.assertFalse(result["history"][0]["all_fields_exact"])
        self.assertTrue(result["history"][1]["all_fields_exact"])
        self.assertFalse(result["current_variants_vs_source"][0]["all_fields_exact"])
        json.dumps(result, allow_nan=False)

    def test_total_history_budget_is_checked_before_any_copy_and_capture_is_atomic(self):
        cap, records = scene();history = ActorFieldHistory(np, lambda mesh: mesh, max_bytes=20)
        copied = [];original = history._copy_field
        history._copy_field = lambda values: copied.append(values.nbytes) or original(values)
        history.capture("first96", cap, records)
        self.assertEqual(sorted(copied), [4, 16]);copied.clear()
        cap.clones[TARGET].data["uv:Fitted_armor_lamellae"][2][0, 0] = 9
        with self.assertRaisesRegex(RuntimeError, "pre-copy budget"):
            history.capture("last96", cap, records)
        self.assertEqual(copied, [])
        self.assertEqual(history.retained_bytes, 20)
        self.assertEqual(len(history.receipt()["captures"]), 1)
        too_small = ActorFieldHistory(np, lambda mesh: mesh, max_bytes=19)
        too_small._copy_field = lambda values: self.fail("copy happened before preflight")
        with self.assertRaisesRegex(RuntimeError, "pre-copy budget"): too_small.capture("first", cap, records)

    def test_signed_zero_and_one_ulp_report_exact_bits_without_tolerance(self):
        cap, records = scene(np.array([[0., 1.]], np.float32))
        history = ActorFieldHistory(np, lambda mesh: mesh);history.capture("first96", cap, records)
        current = np.array([[-0., np.nextafter(np.float32(1), np.float32(2))]], np.float32)
        cap.clones[TARGET].data["uv:Fitted_armor_lamellae"] = ("CORNER", "FLOAT2", current)
        history.capture("last96", cap, records)
        field = history.compare("last96", "first96")["history"][0]["fields"]["uv:Fitted_armor_lamellae"]
        self.assertFalse(field["exact"]);self.assertEqual(field["changed_values"], 2)
        self.assertEqual(field["maximum_ulp"], 1)
        self.assertEqual(field["examples"][0]["current_bytes_hex"], "00000080")
        self.assertEqual(field["examples"][1]["ordered_code_distance"], 1)
        self.assertEqual(field["maximum_absolute_error"], float(np.spacing(np.float32(1))))

    def test_attribute_classes_missing_fields_and_fresh_reference_variant_comparison(self):
        cap, records = scene();history = ActorFieldHistory(np, lambda mesh: mesh)
        for record in records.values():
            if record.prototype.data is not None:
                record.prototype.data["attr:CAT_Native_Coord_5"] = ("POINT", "FLOAT_VECTOR", np.ones((3, 3), np.float32))
        history.capture("last96", cap, records)
        fresh = deepcopy(records)
        fresh["second"].prototype.data["attr:sprite_team"][2][0, 0] = 0
        history.capture("last96_reference", cap, fresh)
        result = history.compare("last96_reference", "last96")
        self.assertEqual(result["history"][2]["materials"], [202])
        self.assertFalse(result["history"][2]["fields"]["attr:sprite_team"]["exact"])
        generated = result["current_variants_vs_source"][0]["fields"]["attr:CAT_Native_Coord_5"]
        self.assertEqual(generated["classification"], "generated_object_coordinate")
        self.assertFalse(generated["prior_present"])
        self.assertEqual(result["history"][0]["fields"]["uv:Fitted_armor_lamellae"]["classification"], "uv_layer")
        self.assertFalse(result["quality_equivalence_verified"])

    def test_exact_target_singleton_coverage_and_numeric_layout_fail_closed(self):
        for mutation in ("missing", "duplicate", "joined", "nonnumeric", "strided"):
            cap, records = scene()
            if mutation == "missing": del records["second"]
            elif mutation == "duplicate": records["second"].logical_assignments = records["first"].logical_assignments
            elif mutation == "joined": records["first"].logical_assignments += (("other", (1,)),)
            elif mutation == "nonnumeric": cap.clones[TARGET].data["uv:bad"] = ("CORNER", "FLOAT2", np.array([[object()]], object))
            else: cap.clones[TARGET].data["uv:bad"] = ("CORNER", "FLOAT2", np.zeros((4, 4), np.float32)[:, ::2])
            with self.subTest(mutation=mutation), self.assertRaises(RuntimeError):
                ActorFieldHistory(np, lambda mesh: mesh).capture("first96", cap, records)

    def test_history_labels_and_metadata_shape_changes_are_bounded(self):
        cap, records = scene();history = ActorFieldHistory(np, lambda mesh: mesh)
        history.capture("first96", cap, records)
        with self.assertRaisesRegex(RuntimeError, "Unique bounded"): history.capture("first96", cap, records)
        cap.clones[TARGET].data["uv:Fitted_armor_lamellae"] = ("CORNER", "FLOAT2", np.zeros((1, 2), np.float32))
        history.capture("last96", cap, records)
        diff = history.compare("last96", "first96")["history"][0]["fields"]["uv:Fitted_armor_lamellae"]
        self.assertFalse(diff["layout_equal"])
        for i in range(4): history.capture("reference"+str(i), cap, records)
        with self.assertRaisesRegex(RuntimeError, "Unique bounded"): history.capture("extra", cap, records)

    def test_empty_fields_and_nonfinite_values_remain_json_safe_exact_evidence(self):
        cap, records = scene()
        cap.clones[TARGET].data["attr:empty"] = ("EDGE", "FLOAT", np.empty((0, 1), np.float32))
        cap.clones[TARGET].data["uv:Fitted_armor_lamellae"][2][0, 0] = np.nan
        history = ActorFieldHistory(np, lambda mesh: mesh)
        history.capture("first96", cap, records);history.capture("last96", cap, records)
        result = history.compare("last96", "first96")
        self.assertTrue(result["history"][0]["fields"]["attr:empty"]["exact"])
        nan = result["history"][0]["fields"]["uv:Fitted_armor_lamellae"]
        self.assertTrue(nan["exact"]);self.assertEqual(nan["nonfinite_pairs"], 1)
        json.dumps(result, allow_nan=False)


if __name__ == "__main__": unittest.main()
