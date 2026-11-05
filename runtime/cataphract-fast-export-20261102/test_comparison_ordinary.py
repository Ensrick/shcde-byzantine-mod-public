"""Small pure mode/domain controls; no native process or packet corpus."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import composition_quality_probe as q
import comparison_ordinary as o
from test_quality_case_recipe import RecipeFixture


class OrdinaryTests(unittest.TestCase):
    def test_default_cli_and_historical_authority_remain_off(self):
        args = q.parse_args(["--out", "x", "--source-ref", "a"*40, "--start-token", "y"])
        self.assertFalse(args.ordinary_baseline)
        q.validate_comparison_mode({}, False)
        q.validate_comparison_mode({"ordinaryBaselineDiagnostic": False}, False)
        q.validate_comparison_mode({"ordinaryBaselineDiagnostic": True}, True)

    def test_mode_must_be_exact_and_match_at_renewal(self):
        for hold, mode in (({}, True), ({"ordinaryBaselineDiagnostic": True}, False),
                ({"ordinaryBaselineDiagnostic": False}, True), ({"ordinaryBaselineDiagnostic": 1}, True),
                ({"ordinaryBaselineDiagnostic": "true"}, True)):
            with self.subTest(hold=hold), self.assertRaises(RuntimeError):
                q.validate_comparison_mode(hold, mode)

    def variant(self, preserve=False):
        return dict(exact_tile_materials_requested=True, exact_tile_materials_enabled=True,
            exact_material_film_proofs=24, exact_tile_materials_report=dict(requested_derived_materials=145),
            films=[dict(derived_material_ids=145, mesh_palette_cohorts=237 if preserve else 188) for _ in range(24)])

    def test_only_legacy188_and_explicit_preserved237_variants(self):
        legacy = self.variant()
        self.assertEqual(o.validate_finite_variant(legacy, [] )["mesh_palette_cohorts"], 188)
        legacy.update(preserve_geometry_cohorts_requested=False, preserve_geometry_cohorts_enabled=False)
        self.assertEqual(o.validate_finite_variant(legacy, [])["derived_materials"], 145)
        preserved = self.variant(True)
        preserved.update(preserve_geometry_cohorts_requested=True, preserve_geometry_cohorts_enabled=True)
        self.assertEqual(o.validate_finite_variant(preserved, ["--preserve-geometry-cohorts"])["mesh_palette_cohorts"], 237)

    def test_bad_mode_flag_count_or_incomplete_variant_refused(self):
        bad = []
        for mode in (0, 1, "true", None):
            value = self.variant(); value["preserve_geometry_cohorts_requested"] = mode; bad.append((value, []))
        bad += [(self.variant(), ["--preserve-geometry-cohorts"]), (self.variant(True), [])]
        for key, value in (("exact_tile_materials_requested", False), ("exact_tile_materials_enabled", False),
                           ("exact_material_film_proofs", 23)):
            case = self.variant(); case[key] = value; bad.append((case, []))
        for derived, geometry in ((144, 188), (145, 237), (145, True), (146, 188)):
            case = self.variant(); case["films"][-1] = dict(derived_material_ids=derived, mesh_palette_cohorts=geometry)
            bad.append((case, []))
        case = self.variant(); case["exact_tile_materials_report"]["requested_derived_materials"] = 144; bad.append((case, []))
        for value, argv in bad:
            with self.subTest(value=value, argv=argv), self.assertRaises(RuntimeError): o.validate_finite_variant(value, argv)

    def test_recipe_selects_candidate_identity_but_receipt_and_supervisor_mismatches_refuse(self):
        with tempfile.TemporaryDirectory(prefix="ordinary_recipe_", dir=q.WORK) as temp:
            fixture = RecipeFixture(Path(temp), phase=True); case = fixture.load()
            fresh, supervision, domain, selected = fixture.receipts()
            overlay = o.OrdinaryAgainstExact(case)
            self.assertIs(overlay.recipe, case)
            self.assertEqual(overlay.providers["fresh"], (case.fresh_path, case.fresh_sha256))
            case.validate(fresh, supervision, domain, selected)
            for changed in (replace(case, source_ref="d"*40), replace(case, worker_sha256="e"*64)):
                with self.assertRaises(ValueError): changed.validate(fresh, supervision, domain, selected)
            for changed in (replace(case, recipe_id="slice11-phase96"), replace(case, source_ref="bad"),
                            replace(case, worker_sha256=True)):
                with self.assertRaises(RuntimeError): o.OrdinaryAgainstExact(changed)

    def fixture(self):
        keys = [(f, "part_"+str(p)) for f in range(8) for p in range(74)]
        keys += [(f, "shadow_"+str(p)) for f in range(8) for p in range(6)]
        left = {k: (Path("old"), dict(face=k[0], part=k[1], file="old", bytes=16, sha256="a"*64)) for k in keys}
        overlay = SimpleNamespace(left=left, right=dict(left), files={})
        rows = [dict(face=f, case=p, file="new", bytes=16, sha256="b"*64) for f, p in keys if not p.startswith("shadow_")]
        return overlay, rows

    def test_only_left592_colors_replaced_and_same48_shadow_objects_preserved(self):
        overlay, rows = self.fixture(); before = deepcopy(overlay.right)
        shadow = {k: v for k, v in overlay.left.items() if k[1].startswith("shadow_")}
        with patch.object(q, "checked_packet", return_value=Path("new")) as check:
            o.replace_left_colors(overlay, rows, Path("root"), lambda: None)
        self.assertEqual(check.call_count, 592)
        self.assertEqual(overlay.right, before)
        self.assertEqual(sum(overlay.left[k] != v for k, v in before.items()), 592)
        self.assertTrue(all(overlay.left[k] is overlay.right[k] is v for k, v in shadow.items()))
        self.assertEqual(overlay.files, {"new": (16, "b"*64)})

    def test_duplicate_missing_or_foreign_color_refused_before_packet_io(self):
        for change in (lambda r: r[:-1], lambda r: r[:-1]+[r[0]],
                       lambda r: r[:-1]+[dict(r[-1], case="foreign")]):
            overlay, rows = self.fixture(); before = deepcopy(overlay.left)
            with patch.object(q, "checked_packet") as check, self.assertRaises(RuntimeError):
                o.replace_left_colors(overlay, change(rows), Path("root"), lambda: None)
            check.assert_not_called(); self.assertEqual(overlay.left, before)

    def test_even_strict_finite_pass_stays_diagnostic_nonpromotable(self):
        overlay = SimpleNamespace(diagnostic=dict(diagnostic_only=True))
        run = o.DiagnosticRun(overlay, Path("out"), lambda: None)
        with patch.object(q.QualityRun, "run", return_value=dict(complete=True, finite_overlay_quality_passed=True)):
            result = run.run()
        self.assertTrue(result["finite_overlay_quality_passed"])
        self.assertFalse(result["promotable"])
        self.assertFalse(result["quality_equivalence_verified"])
        self.assertFalse(result["historical_quality_verified"])


if __name__ == "__main__": unittest.main()
