"""Exercise the actual normalized packer against the proposed scalar observer."""
from contextlib import nullcontext
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from native_packet import encode
from original_facing_group import OriginalFacingGroupPlanner
from phase1_team_observer import FILM_EXTENTS, PhaseOneTeamObserver, capture_one_film
from render_catalog import SourceRenderCatalog
from test_original_facing_group import frozen_packer


class PhaseOneTeamObserverChecks(unittest.TestCase):
    def fixtures(self):
        entry = "shield_10_black__face_4"
        fields = SimpleNamespace(rgba=np.ones((1, 1, 4), np.float32),
            aid=np.full((1, 1), 14.286, np.float32), weight=np.full((1, 1), .5, np.float32),
            team=np.full((1, 1), .243, np.float32))
        for array in vars(fields).values():
            array.flags.writeable = False
        plan = SimpleNamespace(width=1, height=1, placements=[(entry, 0, 0)])
        return entry, fields, plan, {entry: (382, 321, 1, 1)}

    def test_observed_ratio_matches_actual_packer(self):
        entry, fields, plan, boxes = self.fixtures()
        observer = PhaseOneTeamObserver(entry, plan, boxes, np, action="lance_walk", source_frame=1)
        observer.observe(fields)
        packet, _ = encode(fields.rgba, fields.aid / fields.weight, fields.team / fields.weight,
                           (382, 321), original_facing_groups=True)
        result = observer.finish(packet)
        self.assertEqual(result["native_xy"], [382, 321])
        self.assertEqual(result["stored_depth_mm"], 28572)
        self.assertNotEqual(result["raw_team_bits"], result["normalized_team_bits"])

        other, _ = encode(fields.rgba, fields.aid / fields.weight, fields.team, (382, 321))
        with self.assertRaisesRegex(ValueError, "actual encoded word"):
            observer.finish(other)
        other_depth, _ = encode(fields.rgba, fields.aid / fields.weight + .001,
                                fields.team / fields.weight, (382, 321), original_facing_groups=True)
        with self.assertRaisesRegex(ValueError, "Observed depth"):
            observer.finish(other_depth)
        with self.assertRaisesRegex(ValueError, "One observation"):
            observer.observe(fields)

    def test_wrong_frame_and_wrong_crop_fail_closed(self):
        entry, fields, plan, boxes = self.fixtures()
        with self.assertRaisesRegex(ValueError, "source frame 1"):
            PhaseOneTeamObserver(entry, plan, boxes, np, action="lance_walk", source_frame=True)
        boxes[entry] = (0, 0, 1, 1)
        with self.assertRaisesRegex(ValueError, "outside"):
            PhaseOneTeamObserver(entry, plan, boxes, np, action="lance_walk", source_frame=1)

    def test_only_the_target_original_film_reaches_renderer_and_packet_encoder(self):
        for face, target, case_index, group in ((4, "shield_10_black", 41, 1), (5, "shield_15_black", 54, 2)):
            with self.subTest(face=face):
                self.check_original_film(face, target, case_index, group)

    def check_original_film(self, face, target, case_index, group):
        key = f"{target}__face_{face}"
        _, fields, _, _ = self.fixtures()
        x, y = (382, 321) if face == 4 else (332, 316)
        cases = [f"case_{index}" for index in range(74)]
        cases[case_index] = target
        first = 14 if group == 1 else 44
        staged = tuple(f"{case}__face_{face}" for case in cases[first:first + 30])
        views = {f"{case}__face_{direction}": (case, direction)
                 for case in cases for direction in range(8)}
        boxes = dict.fromkeys(views, (200, 200, 8, 8))
        boxes[key] = (x, y, 1, 1)
        events = []
        cap = SimpleNamespace(phase=1, full_source=True, plan_policy=OriginalFacingGroupPlanner,
            max_contexts=30, max_pixels=2**21, entry_views=views, render_keys=cases,
            s=SimpleNamespace(view_layers=[object()], cycles=SimpleNamespace(samples=64, seed=0,
                use_animated_seed=False, use_adaptive_sampling=False, use_denoising=False)))
        cap.render_catalog = SourceRenderCatalog(cap)
        cap.restore_single = lambda: events.append("reset")
        cap._boxes = lambda entries: boxes
        cap._stage_pool = lambda entries: events.append(entries)
        cap._set_pool_visibility = lambda: events.append("hide")
        cap._field_layout = lambda: "layout"
        cap.fields = SimpleNamespace(mute=True)
        cap.encode = lambda *args: encode(*args, original_facing_groups=True)
        class DirectPoolReadback:
            def __init__(self):
                self.cap, self.entered, self.closed = cap, True, False

        cap.render_backend = DirectPoolReadback()

        def render(plan, crop_boxes, arm, active, *, field_observer):
            self.assertIs(crop_boxes, boxes)
            self.assertEqual(arm, "pbr2x")
            self.assertEqual(tuple(active), staged)
            cap.fields.mute = False
            values = {}
            _, px, py = plan.placements[case_index - first]
            for name, scalar in vars(fields).items():
                shape = (plan.height, plan.width) + scalar.shape[2:]
                values[name] = np.zeros(shape, dtype=np.float32)
                values[name][py, px] = scalar[0, 0]
                values[name].flags.writeable = False
            field_observer(SimpleNamespace(**values))
            events.append("render")
            record = dict(rgba=fields.rgba, depth=fields.aid / fields.weight,
                          team=fields.team / fields.weight, origin=(x, y))
            return dict.fromkeys(active, record), dict(arm=arm, transport="direct", entries=len(active))

        cap._render_arm = render
        modules = dict(bpy=SimpleNamespace(context=SimpleNamespace(temp_override=lambda **_: nullcontext())),
            native_scale_probe=SimpleNamespace(PixelScale=lambda _: SimpleNamespace(set=events.append)),
            original_depth14_control=SimpleNamespace(
                _restore_current=lambda _, saved, *_args: events.append(("restore", saved))),
            pool_readback=SimpleNamespace(DirectPoolReadback=DirectPoolReadback),
            view_batch=SimpleNamespace(plan_batches=frozen_packer()))
        # The source planner and packer are real. These small synthetic crops
        # have their own extent, unlike the two pinned native frame layouts.
        schedule = OriginalFacingGroupPlanner(cases, views, boxes, frozen_packer(),
            full_source=True, mode="pbr2x", max_contexts=30, max_pixels=2**21)
        film = next(row for row in schedule.films if row.facing == face and row.group == group)
        with patch.dict(sys.modules, modules):
            with self.assertRaisesRegex(ValueError, "one-film scope"):
                capture_one_film(cap, np, key, action="lance_walk",
                                 before_sampling=lambda: self.fail("Unreviewed film admitted"))
        events.clear()
        with patch.dict(sys.modules, modules), patch.dict(FILM_EXTENTS, {key: (film.plan.width, film.plan.height)}):
            backend, cap.render_backend = cap.render_backend, None
            with self.assertRaisesRegex(ValueError, "entered direct"):
                capture_one_film(cap, np, key, action="lance_walk",
                                 before_sampling=lambda: self.fail("Stock EXR fallback admitted"))
            self.assertEqual(events, [])
            cap.render_backend = backend
            receipt, _packet = capture_one_film(cap, np, key, action="lance_walk",
                                               before_sampling=lambda: events.append("admit"))
            self.assertEqual(events, ["reset", 2, staged, "admit", "render", "hide", ("restore", "layout")])
            self.assertTrue(cap.fields.mute)
            events.clear()

            def refuse():
                raise RuntimeError("sampling deferred")

            with self.assertRaisesRegex(RuntimeError, "sampling deferred"):
                capture_one_film(cap, np, key, action="lance_walk", before_sampling=refuse)
            self.assertEqual(events, ["reset", 2, staged, "hide", ("restore", "layout")])
        self.assertEqual(receipt["sample"]["native_xy"], [x, y])
        self.assertEqual(receipt["sample"]["stored_depth_mm"], 28572)
        self.assertEqual(receipt["facing"], face)
        self.assertEqual(receipt["group"], group)
        self.assertFalse(receipt["bank_credit"])


if __name__ == "__main__":
    unittest.main()
