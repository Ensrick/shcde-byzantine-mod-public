"""Actual planner/render-method controls with fake Blender and real CLY1 encoding.

These do not establish native render fidelity or performance; Root owns that
finite GPU pilot. No Blender, original model or production bank is opened here.
"""
import ast
import importlib.util
from pathlib import Path
import math
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent


class FakeMatrix:
    @staticmethod
    def Rotation(angle, size, axis):
        assert size == 4 and axis == "Z"
        result = np.eye(4)
        c, s = math.cos(angle), math.sin(angle)
        result[:2, :2] = ((c, -s), (s, c))
        return result

    @staticmethod
    def Translation(vector):
        result = np.eye(4)
        result[:3, 3] = vector
        return result


class RoundTripClone:
    """Deliberately lossy RNA boundary, not Blender decomposition emulation."""
    def __init__(self, matrix):
        self._matrix = matrix.copy()
        self.writes = 0

    @staticmethod
    def roundtrip(matrix):
        result = matrix.copy()
        result[:3, :3] = np.round(result[:3, :3], 5)
        return result

    @property
    def matrix_world(self):
        return self._matrix

    @matrix_world.setter
    def matrix_world(self, value):
        self.writes += 1
        self._matrix = self.roundtrip(value)


class FakeSelective:
    def __init__(self, item, scratch, *, selected, prepared=None):
        self.prepared_received = prepared
        self.advance_calls = []
        self.scratch = Path(scratch)
        self.cases = {key: dict(key=key, role="horse", objects={"body"},
            groups={"body": "horse"}, slots={"body": ["material"]},
            advance=lambda f, key=key: self.advance_calls.append((key, f))) for key in selected}
        self.sources = {"body": object()}
        self.rows, self.phase = [], None
        self.clones, self.tiles, self.tile_geometry = {}, {}, {}
        self.face, self.coordinates, self.coordinate_matrices = None, {}, {}
        self.original_clip_end = 60.

    def snapshot(self, frame):
        for case in self.cases.values():
            if case["advance"]:
                case["advance"](frame)
        self.phase = frame
        self.face = None

    def diagnostics(self):
        return dict(frozen_batch=True)

    def assert_render_isolation(self):
        self.isolation_checked = True


render_calls = []
fake_bpy = NS(data=NS(images=None), context=NS(view_layer=NS(update=lambda: None)),
              ops=NS(render=NS(render=lambda: render_calls.append(True))))
# Execute the actual frozen facing function at controlled Blender/Matrix edges.
frozen_capture = HERE.parents[1]/"art/cataphract/production/full_variants_20261028/capture.py"
native_tree = ast.parse(frozen_capture.read_text(encoding="utf-8"))
native_cls = next(n for n in native_tree.body if isinstance(n, ast.ClassDef) and n.name == "Capture")
native_face = next(n for n in native_cls.body if isinstance(n, ast.FunctionDef) and n.name == "facing")
native_ns = dict(math=math, Matrix=FakeMatrix, bpy=fake_bpy)
exec(compile(ast.Module(body=[native_face], type_ignores=[]), str(frozen_capture), "exec"), native_ns)
FakeSelective.facing = native_ns["facing"]
spec = importlib.util.spec_from_file_location("face_batch_under_test", HERE / "view_batch.py")
view = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = view
with patch.dict(sys.modules, {"selective": NS(SelectiveCapture=FakeSelective), "bpy": fake_bpy,
                              "mathutils": NS(Matrix=FakeMatrix)}):
    sys.path.insert(0, str(HERE))
    spec.loader.exec_module(view)


def native_encode():
    path = HERE.parents[1] / "art/cataphract/production/full_variants_20261028/layer_packet.py"
    spec = importlib.util.spec_from_file_location("real_native_packet_for_face_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.encode


def capture(scratch="unused", *, faces=range(8), selected=("horse_Bay",), **kw):
    with patch.object(view, "_native_encoder", return_value=native_encode()):
        return view.FaceBatchCapture({}, scratch, selected=selected, faces=faces, **kw)


class PlannerTests(unittest.TestCase):
    def test_original_shelf_order_and_gutters(self):
        boxes = {"b": (10, 20, 40, 30), "a": (10, 20, 40, 30), "c": (10, 20, 40, 20)}
        plans = view.plan_batches(boxes, width=128, max_pixels=10000)
        self.assertEqual(len(plans), 1)
        self.assertEqual(plans[0].placements, (("a", 4, 4), ("b", 52, 4), ("c", 4, 42)))
        self.assertEqual(plans[0].height, 66)

    def test_count_and_pixel_splits_cover_exactly_once_without_overlap(self):
        boxes = {"entry" + str(i): (10, 20, 40 + i % 5, 25 + i % 3) for i in range(80)}
        plans = view.plan_batches(boxes, width=256, max_pixels=256*100, max_entries=9)
        names = []
        for plan in plans:
            self.assertLessEqual(plan.pixels, 25600)
            self.assertLessEqual(len(plan.placements), 9)
            for i, (key, x, y) in enumerate(plan.placements):
                w, h = boxes[key][2:]
                self.assertGreaterEqual(x, 4)
                self.assertGreaterEqual(y, 4)
                self.assertLessEqual(x+w+4, plan.width)
                self.assertLessEqual(y+h+4, plan.height)
                for other, ox, oy in plan.placements[:i]:
                    ow, oh = boxes[other][2:]
                    self.assertTrue(x >= ox+ow or ox >= x+w or y >= oy+oh or oy >= y+h)
                names.append(key)
        self.assertEqual(set(names), set(boxes))
        self.assertEqual(len(names), len(set(names)))

    def test_invalid_or_unfittable_budget_refuses(self):
        box = {"one": (10, 10, 100, 100)}
        for kw in (dict(max_pixels=1000), dict(max_entries=64), dict(max_pixels=8*1024*1024+1),
                   dict(width=True), dict(width=100)):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                view.plan_batches(box, **kw)
        for box in ({}, {"one": (10, 10, -1, 20)}, {"one": (10., 10, 20, 20)}):
            with self.assertRaises(ValueError):
                view.plan_batches(box)
        for box in ({"wide": (10, 10, 5000, 100)}, {"tall": (10, 10, 10, 2049)}):
            with self.assertRaisesRegex(ValueError, "packet/tile"):
                view.plan_batches(box, width=8192, max_pixels=8*1024*1024)

    def test_explicit_native_facings_only(self):
        self.assertEqual(view.validate_faces([7, 1, 0]), (7, 1, 0))
        for faces in ([], [0, 0], [8], [-1], [True], [1.0]):
            with self.assertRaises(ValueError):
                view.validate_faces(faces)

    def test_default32_and_explicit33_63_split_same_views_without_loss(self):
        boxes = {f"entry{i:03d}": (10, 10, 10, 10) for i in range(80)}
        for capacity, counts in ((32, [32, 32, 16]), (33, [33, 33, 14]), (63, [63, 17])):
            kwargs = {} if capacity == 32 else dict(max_entries=capacity)
            plans = view.plan_batches(boxes, width=1536, max_pixels=4*1024*1024, **kwargs)
            self.assertEqual([len(p.placements) for p in plans], counts)
            self.assertEqual([e for p in plans for e, _, _ in p.placements], sorted(boxes))

    def test_clip_default_unchanged_and_expanded_contexts_cover_original_range(self):
        for count in (1, 16, 32, 33):
            self.assertEqual(view.context_clip_end(count, 60.), 3400.)
        for count in (35, 63):
            clip = view.context_clip_end(count, 60.)
            self.assertEqual(clip, 100.*(count-1)+62.)
            self.assertGreater(clip, 100.*(count-1)+60.)
        for count in (0, -1, 64, True, 33.):
            with self.subTest(count=count), self.assertRaises(ValueError):
                view.context_clip_end(count, 60.)
        for far in (0, -1, True, float("nan"), float("inf")):
            with self.subTest(far=far), self.assertRaises(ValueError):
                view.context_clip_end(63, far)

    def test_context_capacity_requires_explicit_bounded_integer(self):
        c = capture()
        self.assertEqual(c.max_contexts, 32)
        for capacity in (33, 63, 32):
            c.max_contexts = capacity
            self.assertEqual(c.max_contexts, capacity)
        for capacity in (0, -1, 64, True, 32., float("nan")):
            with self.subTest(capacity=capacity), self.assertRaises(ValueError):
                c.max_contexts = capacity
        self.assertEqual(c.max_contexts, 32)


class MetadataTests(unittest.TestCase):
    def test_prepared_data_is_forwarded_as_exact_object_and_defaults_to_none(self):
        data = {"refs": {"original": object()}, "donors": {"original": object()}}
        self.assertIs(capture(prepared=data).prepared_received, data)
        self.assertIsNone(capture().prepared_received)

    def test_faces_share_source_objects_slots_and_advance_once_per_snapshot(self):
        c = capture(faces=range(8), selected=("horse_Bay", "horse_White"))
        self.assertEqual(len(c.cases), 16)
        self.assertEqual(set(c.sources), {"body"})
        for entry, (base, _) in c.entry_views.items():
            self.assertIs(c.cases[entry]["objects"], c.base_cases[base]["objects"])
            self.assertIs(c.cases[entry]["slots"], c.base_cases[base]["slots"])
        c.snapshot(96)
        c.snapshot(96)  # Same source frame may still need its holder reapplied.
        self.assertEqual(c.advance_calls, [("horse_Bay", 96), ("horse_White", 96)]*2)
        self.assertFalse(c.diagnostics()["frozen_batch"])
        self.assertFalse(c.diagnostics()["native_precision_and_output_qualified"])

    def test_crop_math_matches_frozen_facing_matrix(self):
        c = capture()
        points = np.array([[-1, -.5, 0], [.7, .8, 0], [0, 1, .2]])
        c.points = {"body": points}
        c.cam = NS(W=200, H=200, to_px=lambda q: np.column_stack((q[:, 0]*10+100, 100-q[:, 1]*10)))
        c.phase = 96
        boxes = c._boxes(c.entry_views)
        for entry, (_, face) in c.entry_views.items():
            rot = np.array(FakeMatrix.Rotation(math.radians((3-face)*45), 4, "Z"))[:3, :3]
            p = c.cam.to_px(points @ rot.T)
            expected = (int(np.floor(p[:, 0].min()))-6, int(np.floor(p[:, 1].min()))-6,
                        int(np.ceil(p[:, 0].max()))-int(np.floor(p[:, 0].min()))+12,
                        int(np.ceil(p[:, 1].max()))-int(np.floor(p[:, 1].min()))+12)
            self.assertEqual(boxes[entry], expected)

    def test_actual_batch_method_splits_and_accepts_case_face_pairs(self):
        c = capture(faces=range(8), max_pixels=1536*35)
        c.phase = 96
        c._boxes = lambda entries: {e: (10, 10, 200, 20) for e in entries}
        groups = []
        def group(plan, boxes):
            groups.append(plan)
            return {c.entry_views[e]: e for e, _, _ in plan.placements}
        c._render_group = group
        result = c.batch_faces()
        self.assertEqual(set(result), {("horse_Bay", face) for face in range(8)})
        self.assertEqual(len(groups), 2)
        self.assertEqual(set(c.batch_faces([("horse_Bay", 3)])), {("horse_Bay", 3)})
        with self.assertRaises(ValueError):
            c.batch_faces([("horse_Bay", 3), ("horse_Bay", 3)])

    def test_actual_batch_capacity_opt_in_and_default_restore(self):
        c = capture(selected=tuple(f"case{i:02d}" for i in range(10)), max_contexts=63,
                    max_pixels=4*1024*1024)
        c.phase = 96
        c._boxes = lambda entries: {e: (10, 10, 10, 10) for e in entries}
        groups = []
        def group(plan, boxes):
            groups.append(len(plan.placements))
            return {c.entry_views[e]: e for e, _, _ in plan.placements}
        c._render_group = group
        self.assertEqual(len(c.batch_faces()), 80)
        self.assertEqual(groups, [63, 17])
        c.max_contexts = 32
        groups.clear()
        self.assertEqual(len(c.batch_faces()), 80)
        self.assertEqual(groups, [32, 32, 16])

    def test_output_retention_budget_refuses_before_render(self):
        c = capture(max_output_pixels=1)
        c.phase = 96
        c._boxes = lambda entries: {e: (10, 10, 2, 2) for e in entries}
        c._render_group = lambda *a: self.fail("Must refuse before GPU work")
        with self.assertRaisesRegex(ValueError, "Retained"):
            c.batch_faces()


class RenderMethodTests(unittest.TestCase):
    def test_facing_readbacks_are_copied_and_cached_only_until_snapshot(self):
        c = capture(faces=range(8))
        c.matrices = {"body": FakeMatrix.Translation([.2, .3, .4])}
        clone = RoundTripClone(np.eye(4))
        c.clones = {"body": clone}
        first = c._facing_matrices(0)
        expected = clone.matrix_world.copy()
        self.assertEqual(clone.writes, 1)
        self.assertIs(c._facing_matrices(0), first)
        self.assertEqual(clone.writes, 1)
        clone.matrix_world[0, 3] += 100  # Cached values cannot be a live RNA view.
        np.testing.assert_array_equal(first["body"], expected)
        for face in range(1, 8): c._facing_matrices(face)
        self.assertEqual(len(c._native_face_matrices), 8)
        with self.assertRaises(RuntimeError): c._facing_matrices(8)
        c.snapshot(97)
        self.assertEqual(c._native_face_matrices, {})
        c._facing_matrices(0)
        self.assertEqual(clone.writes, 9)

    def test_equal_bool_int_writes_skip_setters_and_changed_values_forward(self):
        class Properties:
            def __init__(self):
                object.__setattr__(self, "values", dict(hide_render=True, pass_index=100))
                object.__setattr__(self, "writes", [])
            def __getattr__(self, name):
                return self.values[name]
            def __setattr__(self, name, value):
                self.writes.append((name, value))
                self.values[name] = value
        props = Properties()
        view.set_changed_scalar(props, "hide_render", True)
        view.set_changed_scalar(props, "pass_index", 100)
        self.assertEqual(props.writes, [])
        view.set_changed_scalar(props, "hide_render", False)
        view.set_changed_scalar(props, "pass_index", 200)
        self.assertEqual(props.writes, [("hide_render", False), ("pass_index", 200)])
        for value in (1., np.int64(1), np.eye(4)):
            with self.assertRaises(TypeError):
                view.set_changed_scalar(props, "pass_index", value)

    def test_real_render_method_preserves_transforms_lights_masks_and_native_encoder(self):
        with tempfile.TemporaryDirectory(prefix="face-batch-test-") as temp:
            c = capture(temp, faces=[0, 1])
            c.phase, c.mask_mode = 96, "native"
            c.native_cfg = {"canvas": dict(width=100, height=100)}
            c.s = NS(render=NS(engine="CYCLES", threads=2), cycles=NS(device="GPU", samples=64))
            c.cam = NS(W=200, H=200, ppm=10., right=np.array([1., 0, 0]), up=np.array([0., 1, 0]),
                       d=np.array([0., 0, 1.]), cam=NS(data=NS()))
            source_matrix = FakeMatrix.Translation([.2, .3, .4])
            clone_matrix = FakeMatrix.Translation([1., 2., 3.])
            c.matrices = {"body": source_matrix}
            c.clones = {"body": RoundTripClone(clone_matrix)}
            c.source_lights = [NS(hide_render=False)]
            c.source_light_matrices = [FakeMatrix.Translation([2., 3., 4.])]
            c.tiles = {e: {"body": NS(material_slots=[NS(link="DATA")])} for e in c.entry_views}
            c.tile_lights = {e: [NS()] for e in c.entry_views}
            c.out = NS(file_slots=[NS(path="")])
            c.fields = NS(file_slots=[NS(path="") for _ in range(4)], mute=True)
            boxes = {e: (10, 12, 6, 6) for e in c.entry_views}
            plan = view.plan_batches(boxes, width=64, max_pixels=2000)[0]
            rgba = np.zeros((plan.height, plan.width, 4), np.float32)
            for _, x, y in plan.placements:
                rgba[y+1:y+5, x+1:x+5] = (.2, .3, .4, 1.)
            weight = rgba[:, :, 3].copy()
            fields = NS(rgba=rgba, aid=weight*5., weight=weight, team=weight*.4)
            paths = {}
            for name in ("rgba", "zaid", "weight", "team", "z"):
                p = Path(temp) / ("current_" + name + "_0096.exr")
                p.write_bytes(b"owned fake image")
                paths[name] = p
            def read_native(actual, extent):
                self.assertEqual(set(actual), {"rgba", "zaid", "weight", "team"})
                self.assertEqual(extent, (plan.width, plan.height))
                for p in actual.values():
                    p.unlink()
                return fields
            c.reader = NS(read_native=read_native)
            before = len(render_calls)
            result = c._render_group(plan, boxes)
            self.assertEqual(len(render_calls)-before, 1)
            self.assertEqual(c.cam.cam.data.clip_end, 3400.)
            self.assertEqual(c.diagnostics()["last_batches"][0]["actual_clip_end"], 3400.)
            # Temporary clones follow native facing; original source matrices do not.
            np.testing.assert_array_equal(c.matrices["body"], source_matrix)
            self.assertEqual(c.clones["body"].writes, 2)
            np.testing.assert_array_equal(c.clones["body"].matrix_world,
                RoundTripClone.roundtrip(FakeMatrix.Rotation(math.radians(90), 4, "Z") @ source_matrix))
            for i, (entry, px, py) in enumerate(plan.placements):
                face = c.entry_views[entry][1]
                translation = view.tile_translation(c.cam, boxes[entry], (px, py),
                                                     (plan.width, plan.height), 100.*i)
                transform = FakeMatrix.Translation(translation)
                rotation = FakeMatrix.Rotation(math.radians((3-face)*45), 4, "Z")
                np.testing.assert_array_equal(c.tiles[entry]["body"].matrix_world,
                                              transform @ RoundTripClone.roundtrip(rotation @ source_matrix))
                np.testing.assert_array_equal(c.tile_lights[entry][0].matrix_world,
                                              transform @ c.source_light_matrices[0])
                self.assertEqual(c.tiles[entry]["body"].pass_index, 100*i)
                packet, info, (color, depth, team) = result["horse_Bay", face]
                self.assertEqual(packet[:4], b"CLY1")
                self.assertEqual(struct.unpack_from("<6H", packet, 4), (4, 4, 11, 13, 2, 0))
                raw = zlib.decompress(packet[16:], -15)
                pix = np.frombuffer(raw, dtype=np.dtype([("fields", "<f2", 5), ("depth", "<u2")]))
                np.testing.assert_array_equal(pix["depth"], 5000)
                np.testing.assert_allclose(pix["fields"][:, 4], .4, atol=.0001)
                np.testing.assert_array_equal(color[:, :, 3], fields.rgba[py:py+6, px:px+6, 3])
            self.assertFalse(paths["z"].exists())
            self.assertTrue(c.isolation_checked)

    def test_shader_depth_and_matrix_provenance_are_scoped_to_new_transport(self):
        text = (HERE / "view_batch.py").read_text(encoding="utf-8")
        tree = ast.parse(text)
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "FaceBatchCapture")
        render = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_render_group")
        calls = [n for n in ast.walk(render) if isinstance(n, ast.Call)]
        self.assertFalse(any(isinstance(n.func, ast.Attribute) and n.func.attr == "facing" for n in calls))
        self.assertIn("transform @ matrices[name]", text)
        self.assertIn("matrices = self._facing_matrices(face)", text)
        self.assertIn("light.matrix_world = transform @ matrix", text)
        self.assertIn('set_changed_scalar(obj, "pass_index", int(offset))', text)
        self.assertIn('frozen_batch=False', text)


if __name__ == "__main__":
    unittest.main()
