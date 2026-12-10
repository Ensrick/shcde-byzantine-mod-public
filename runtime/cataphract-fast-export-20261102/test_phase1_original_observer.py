"""Run the actual pinned original batch body with mocked Blender/EXR inputs."""

import builtins
from contextlib import nullcontext
from importlib.util import module_from_spec, spec_from_file_location
import math
import sys
import time
from types import FunctionType, SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from original_facing_group import GROUPS
from phase1_original_observer import FROZEN_TILE, capture_original_film, original_method_code
from phase1_team_observer import FILM_EXTENTS, FILM_GROUPS, SITES


class Matrix:
    @staticmethod
    def Rotation(*_):
        return np.eye(4)

    @staticmethod
    def Translation(_):
        return None


class OriginalObserverChecks(unittest.TestCase):
    def exercise(self, entry, *, recorded_extent=None, wrong_site=False, stale=False, duplicate=False):
        face = int(entry[-1])
        group = FILM_GROUPS[entry]
        target = entry.removesuffix(f"__face_{face}")
        width, height = FILM_EXTENTS[entry]
        cases = [f"case_{index:02}" for index in range(74)]
        first, last = GROUPS[group]
        cases[last - 1] = target
        # Equal shelves yield a 30-context film in the actual frozen packer.
        rows = 3 if height == 243 else 4
        self.assertEqual(height % rows, 0)
        per_row = 10 if rows == 3 else 8
        crop_width = 1536 // per_row - 8
        crop_height = height // rows - 8
        source_x, source_y = SITES[entry]
        box_left, box_top = source_x - 9, source_y - 9
        if wrong_site:
            box_top -= crop_height
        box_points = [[box_left + 6, box_top + 6, 0],
                      [box_left + crop_width - 6, box_top + crop_height - 6, 0]]
        points = {"mesh": np.array(box_points)}
        for key in cases[first:last]:
            points[key] = points["mesh"]
        context = SimpleNamespace(view_layer=SimpleNamespace(update=lambda: None),
                                  temp_override=lambda **_: nullcontext())
        events = []
        fields = {}
        remaining = {"rgba"} if stale else set()

        def render():
            events.append("render")
            for name, value in (("rgba", 1), ("z", 29), ("zaid", 14.5), ("weight", .5), ("team", .25)):
                pixels = np.zeros((height, width, 4), dtype=np.float32)
                for index in range(last - first):
                    y, x = divmod(index, per_row)
                    pixels[y * (crop_height + 8) + 13, x * (crop_width + 8) + 13, :] = value
                fields[name] = pixels
                remaining.add(name)

        class Images:
            def load(self, path, **_):
                flat = fields[path][::-1].ravel()
                return SimpleNamespace(size=(width, height),
                                       pixels=SimpleNamespace(foreach_get=lambda data: np.copyto(data, flat)))

            def remove(self, _):
                pass

        class Scratch:
            def resolve(self):
                return self

            def glob(self, pattern):
                name = pattern.removeprefix("current_").removesuffix("_*.exr")
                scratch = self
                class Path(str):
                    def resolve(self):
                        return SimpleNamespace(parent=scratch)

                    def is_symlink(self):
                        return False

                    def is_file(self):
                        return True

                    def stat(self):
                        return SimpleNamespace(st_size=256)

                    def unlink(self):
                        events.append("unlink")
                        remaining.remove(str(self))

                if pattern == "current_*.exr":
                    return iter(map(Path, remaining))
                count = 2 if duplicate and name == "team" else 1
                return iter([Path(name)] * count if name in remaining else [])

        bpy = SimpleNamespace(context=context, data=SimpleNamespace(images=Images()),
                              ops=SimpleNamespace(render=SimpleNamespace(render=render)))
        packet_spec = spec_from_file_location("phase1_frozen_packet", FROZEN_TILE.with_name("layer_packet.py"))
        packet_module = module_from_spec(packet_spec)
        packet_spec.loader.exec_module(packet_module)
        globals_ = dict(__builtins__=builtins.__dict__, np=np, bpy=bpy, Matrix=Matrix,
                        math=math, time=time, encode=packet_module.encode)
        source = FROZEN_TILE.read_bytes()
        native = compile(source, str(FROZEN_TILE), "exec", dont_inherit=True)
        original = FunctionType(original_method_code(native), globals_)
        frozen = SimpleNamespace(TiledCapture=SimpleNamespace(batch=original))
        staged = SimpleNamespace(efficient=SimpleNamespace(speed_capture=SimpleNamespace(
            cache=SimpleNamespace(frozen=frozen))))
        hybrid = SimpleNamespace(inventory_cases=lambda: cases, staged=staged)
        capture = type("OriginalFixture", (), {"batch": original})()
        capture.phase = 1
        capture.item = {"action": "lance_walk"}
        capture.mask_mode = "native"
        capture.cases = {key: {"objects": [key], "groups": {key: "shield"}, "role": "shield"}
                         for key in cases}
        capture.points = points
        capture.rows = []
        capture.facing = lambda direction: events.append(direction)
        capture.clones = capture.tile_geometry = capture.tile_coords = {}
        capture.tiles = {key: {} for key in cases}
        capture.source_lights = capture.source_light_matrices = []
        capture.tile_lights = dict.fromkeys(cases, [])
        capture.out = SimpleNamespace(file_slots=[SimpleNamespace(path="")])
        capture.fields = SimpleNamespace(file_slots=[SimpleNamespace(path="") for _ in range(4)], mute=False)
        capture.scratch = Scratch()
        zero = np.zeros(3)
        capture.cam = SimpleNamespace(W=768, H=768, ppm=100, d=zero, right=zero, up=zero,
                                     to_px=lambda xy: xy[:, :2], cam=SimpleNamespace(data=SimpleNamespace()))
        capture.s = SimpleNamespace(view_layers=[object()],
            cycles=SimpleNamespace(samples=64, seed=0, use_animated_seed=False, use_denoising=False,
                                   use_adaptive_sampling=False, device="GPU"),
            render=SimpleNamespace(engine="CYCLES", threads_mode="FIXED", threads=2))

        with patch.dict(sys.modules, {"bpy": bpy, "hybrid_batch": hybrid}), patch.dict(
                FILM_EXTENTS, {} if recorded_extent is None else {entry: recorded_extent}):
            if stale or duplicate:
                expected = "fresh EXR scratch" if stale else "bounded owned stock EXR"
                with self.assertRaisesRegex(ValueError, expected):
                    capture_original_film(capture, np, entry, before_sampling=lambda: events.append("admit"))
                self.assertEqual(events, [face] if stale else [face, "admit", "render", *["unlink"] * 4])
                return
            if wrong_site:
                with self.assertRaisesRegex(ValueError, "outside"):
                    capture_original_film(capture, np, entry, before_sampling=lambda: events.append("admit"))
                self.assertEqual(events, [face])
                return
            if recorded_extent:
                with self.assertRaisesRegex(ValueError, "extent"):
                    capture_original_film(capture, np, entry, before_sampling=lambda: events.append("admit"))
                self.assertEqual(events, [face])
                return
            report, packet = capture_original_film(capture, np, entry,
                                                   before_sampling=lambda: events.append("admit"))
        self.assertEqual(events, [face, "admit", "render", *["unlink"] * 5])
        self.assertTrue(packet.startswith(b"CLY1"))
        self.assertEqual(report["sample"]["stored_team"], 14336)
        self.assertEqual(report["sample"]["stored_depth_mm"], 29000)
        self.assertEqual(report["sample"]["native_xy"], [source_x, source_y])
        self.assertEqual(len(capture.rows), 30)
        self.assertFalse(report["bank_credit"])

    def test_original_film_for_each_site(self):
        for entry in FILM_EXTENTS:
            with self.subTest(entry=entry):
                self.exercise(entry)

    def test_bad_extent_refuses_before_real_render_boundary(self):
        self.exercise("shield_10_black__face_4", recorded_extent=(1536, 242))

    def test_wrong_sample_coordinate_refuses(self):
        self.exercise("shield_10_black__face_4", wrong_site=True)

    def test_stale_and_duplicate_exr_files_refuse(self):
        self.exercise("shield_10_black__face_4", stale=True)
        self.exercise("shield_10_black__face_4", duplicate=True)

    def test_loaded_code_must_match_the_pinned_batch(self):
        from phase1_original_observer import instrumented_batch

        source = compile("class TiledCapture:\n def batch(self, keys, face): return {}", str(FROZEN_TILE), "exec")
        altered = FunctionType(original_method_code(source), {})
        with self.assertRaisesRegex(ValueError, "differs from the pinned method"):
            instrumented_batch(altered, None, None)


if __name__ == "__main__":
    unittest.main()
