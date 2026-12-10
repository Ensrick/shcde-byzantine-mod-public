"""Offline checks of the affected coverage observer and exact original plan selection."""
from types import SimpleNamespace
import unittest

import numpy as np

from original_facing_group import OriginalFacingGroupPlanner
from phase2_coverage import EXTENT, FilmCoverage, TARGET, current_film


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.order = (TARGET,) + tuple(f"core_{i}" for i in range(7)) + tuple(f"horse_{i}" for i in range(6))
        self.boxes = {key: (200, 100, 2, 2) for key in self.order}
        self.positions = {key: (index*3, 4) for index, key in enumerate(self.order)}

    def observer(self):
        return FilmCoverage(self.order, EXTENT, self.boxes, self.positions, np)

    def test_distinguishes_empty_combined_and_populated_native_aovs(self):
        width, height = EXTENT
        rgba = np.zeros((height,width,4), np.float32)
        rgba[4,3,3] = .75
        weight = np.zeros((height,width), np.float32)
        weight[4,0] = .25
        arrays = SimpleNamespace(rgba=rgba, weight=weight, aid=weight*8, team=weight*.5)
        for value in vars(arrays).values():
            value.flags.writeable = False
        check = self.observer()
        check.observe(arrays)
        self.assertEqual(check.record["fullFilmPositiveAlpha"], 1)
        self.assertEqual(check.record["tiles"][0]["positive"],
                         dict(alpha=0, weight=1, depth=1, team=1))
        self.assertEqual(check.record["tiles"][1]["positive"]["alpha"], 1)
        self.assertEqual(check.record["tiles"][0]["case"], TARGET)
        self.assertEqual(check.record["tiles"][0]["maxima"]["depth"], 2)
        with self.assertRaises(RuntimeError):
            check.observe(arrays)

    def test_wrong_extent_tile_or_order_refuses(self):
        with self.assertRaises(ValueError):
            FilmCoverage(self.order, (1536,1035), self.boxes, self.positions, np)
        with self.assertRaises(ValueError):
            FilmCoverage(self.order, EXTENT, self.boxes, {**self.positions,TARGET:(1535,4)}, np)
        with self.assertRaises(ValueError):
            FilmCoverage(self.order[::-1], EXTENT, self.boxes, self.positions, np)

    def test_selection_keeps_complete_existing_film_identity(self):
        plan = SimpleNamespace(width=1536, height=1034)
        matching = SimpleNamespace(facing=6, group=0, plan=plan, cases=self.order)
        near = SimpleNamespace(facing=5, group=0, plan=plan, cases=self.order)
        schedule = object.__new__(OriginalFacingGroupPlanner)
        schedule.films = (near, matching)
        self.assertIs(current_film(schedule), matching)
        plan.height += 1
        with self.assertRaises(ValueError):
            current_film(schedule)


if __name__ == "__main__":
    unittest.main()
