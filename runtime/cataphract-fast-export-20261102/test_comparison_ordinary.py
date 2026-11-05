"""Small pure mode/domain controls; no native process or packet corpus."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import composition_quality_probe as q
import comparison_ordinary as o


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
