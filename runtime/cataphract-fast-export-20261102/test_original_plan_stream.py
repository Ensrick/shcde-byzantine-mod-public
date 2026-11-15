"""Source-author controls for optional original-film scheduling; no native RNA.

Use the actual candidate pool and pure original-group planner, with the existing
fake source/renderer fixture. This does not qualify pixels, RAM or native IDs.
"""
import ast
import builtins
import copy
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
from types import MethodType
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / ".git").exists())
FAST = ROOT / "runtime/cataphract-fast-export-20261102"
sys.path.insert(0, str(FAST))
import test_hybrid_batch as base


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


PLANNER_PATH = HERE / 'original_facing_group.py'
assert PLANNER_PATH.resolve() == FAST/'original_facing_group.py'
planner = load("original_facing_group", PLANNER_PATH)
def full_guard_boundary(_, *, memo_guard_images=False):
    if memo_guard_images is not True:
        raise AssertionError("Full production pool must opt into scoped image guard reuse")
    return base.FullSource


FAKES = {"bpy": base.fake_bpy, "mathutils": base.NS(Matrix=base.FakeMatrix),
    "view_batch": base.view,
    "selective": base.NS(SelectiveCapture=base.Source, staged=base.staged),
    "assembly_probe": base.NS(full_capture_class=full_guard_boundary),
    "native_mask": base.NS(copy_mask=lambda material: None),
    "original_facing_group": planner}
with patch.dict(sys.modules, FAKES):
    subject = load("original_plan_pool_under_test", HERE / "hybrid_batch.py")
# Candidate resides in an owned experiment directory; frozen source assets are
# the same immutable recipe as the canonical fixture, not a copied art tree.
subject.FROZEN = base.pool.FROZEN


def capture(*, original=True, **kwargs):
    options = dict(encoder=base.encode)
    if original:
        options.update(full_inventory=True, prepared=object(), max_contexts=30, max_pixels=2**21,
                       plan_policy=planner.OriginalFacingGroupPlanner)
    options.update(kwargs)
    with patch.dict(sys.modules, FAKES):
        cap = subject.create_capture({}, "unused", **options)
    cap.cleanup_reports = []
    cap._cleanup_receipt = lambda report: cap.cleanup_reports.append(copy.deepcopy(report))
    return cap


def controls(cap):
    return (copy.deepcopy(cap.cfg), vars(cap.s.render).copy(),
            tuple(copy.deepcopy(getattr(cap.cam, key)) for key in
                  ("W", "H", "px", "py", "ppm", "pivot_check")),
            cap.cam.cam.data.ortho_scale, cap.cam.cam.data.clip_end,
            cap.fields.mute)


class Tests(unittest.TestCase):
    def test_default_none_and_legacy_missing_field_match_actual934_packets(self):
        old_stream = base.original_stream()
        for mode in ("pbr2x", "hybrid1x"):
            with self.subTest(mode=mode):
                old, current = [], []
                def collect(rows):
                    return lambda key, face, packet, info, fields, extras: rows.append(
                        (key, face, packet, copy.deepcopy(info),
                         tuple(value.tobytes() for value in fields), extras["representation"]))
                options = dict(selected=["core_lamellar_steel", "horse_Bay"],
                               max_contexts=3, tile_width=64)
                baseline = base.varied_stream(capture(original=False, **options))
                candidate = base.varied_stream(capture(original=False, **options))
                # Old constructor-bypassing adapters do not have the new field.
                del candidate.plan_policy
                MethodType(old_stream, baseline)(collect(old), mode=mode)
                native_import = builtins.__import__
                def no_planner(name, *args, **kwargs):
                    if name == "original_facing_group":
                        self.fail("Default stream imported the optional planner")
                    return native_import(name, *args, **kwargs)
                with patch("builtins.__import__", no_planner):
                    report = candidate.stream_views(collect(current), mode=mode)
                self.assertEqual(current, old)
                self.assertEqual(len(current), 16)
                self.assertNotIn("plan_policy", report)

    def test_full592_original_order_xy_dense_offsets_and24_preflights(self):
        cap = base.prepare_stream(capture())
        calls, stages, renders, deliveries = [], [], [], []
        real_pack = subject.plan_batches
        def packing(boxes, **kwargs):
            calls.append((tuple(boxes), dict(kwargs)))
            return real_pack(boxes, **kwargs)
        stage, render = cap._stage_pool, cap._render_arm
        def staged(entries):
            self.assertEqual(len(calls), 24)
            stages.append(tuple(entries))
            stage(entries)
        def rendered(plan, boxes, arm, active, **kwargs):
            self.assertEqual(len(calls), 24)
            self.assertEqual(kwargs, {})  # Default dense offsets, no diagnostic override.
            self.assertEqual(arm, "pbr2x")
            self.assertEqual(active, {entry: index for index, entry in enumerate(stages[-1])})
            renders.append(plan)
            return render(plan, boxes, arm, active)
        cap._stage_pool, cap._render_arm = staged, rendered
        with patch.object(subject, "plan_batches", packing):
            report = cap.stream_fields(lambda identity, *args: deliveries.append(identity))
        expected = []
        for begin, end in ((0, 14), (14, 44), (44, 74)):
            for face in range(8):
                expected.append(tuple(key+"__face_"+str(face) for key in cap.render_keys[begin:end]))
        self.assertEqual(stages, expected)
        self.assertEqual(len(renders), 24)
        self.assertEqual(len(deliveries), 592)
        self.assertEqual(len(set(deliveries)), 592)
        self.assertEqual(set(deliveries), {(key, 96, face) for key in cap.render_keys for face in range(8)})
        for index, plan in enumerate(renders):
            group, face = divmod(index, 8)
            keys, arguments = calls[face*3+group]
            self.assertEqual(plan.width, 1536)
            self.assertEqual(arguments, dict(width=1536, max_pixels=8*1024*1024, max_entries=30))
            bare = {key: (10, 10, 6, 6) for key in keys}
            source = real_pack(bare, **arguments)[0]
            xy = {key: (x, y) for key, x, y in source.placements}
            self.assertEqual(plan.placements, tuple((entry, *xy[cap.entry_views[entry][0]])
                                                   for entry in expected[index]))
            self.assertEqual(subject.context_clip_end(len(keys), cap.original_clip_end), 3400.)
        # The renderer consuming the tested active-index order is unchanged;
        # this source control does not execute native world translations.
        self.assertEqual(ast.dump(ast.parse(inspect.getsource(subject._Pool._render_arm).strip())),
                         ast.dump(ast.parse(inspect.getsource(base.pool._Pool._render_arm).strip())))
        self.assertEqual(report["plan_policy"]["group_sizes"], [14, 30, 30])
        self.assertEqual(report["plan_policy"]["views"], 592)
        self.assertFalse(report["plan_policy"]["native_quality_verified"])
        self.assertFalse(report["plan_policy"]["staging_performed"])

    def test_early_and_last_overcap_census_all24_before_staging_and_restore_camera(self):
        for oversized_film in (1, 24):
            with self.subTest(oversized_film=oversized_film):
                cap = base.prepare_stream(capture())
                before, calls = controls(cap), []
                real_pack = subject.plan_batches
                def packing(boxes, **kwargs):
                    calls.append(tuple(boxes))
                    self.assertEqual(kwargs['max_pixels'],8*2**20)
                    plans = real_pack(boxes, **kwargs)
                    if len(calls) == oversized_film:
                        source = plans[0]
                        return [type(source)(source.width, 1366, source.placements)]
                    return plans
                cap._stage_pool = lambda *args: self.fail("Overcap staged geometry")
                cap._render_arm = lambda *args, **kwargs: self.fail("Overcap rendered")
                with patch.object(subject, "plan_batches", packing):
                    with self.assertRaisesRegex(ValueError, "complete film exceeds2Mi") as error:
                        cap.stream_fields(lambda *args: self.fail("Overcap delivered fields"))
                self.assertEqual(len(calls), 24)
                detail=json.loads(str(error.exception).split('; ',1)[1])
                self.assertLessEqual(len(str(error.exception).split('; ',1)[1].encode()),16384)
                self.assertEqual(detail['schema'],'cat-original-film-preflight/1')
                self.assertEqual((detail['film_limit_pixels'],detail['frozen_packing_limit_pixels']),(2**21,8*2**20))
                self.assertEqual(len(detail['films']),24)
                self.assertFalse(detail['staging_performed'])
                self.assertEqual(detail['over_limit'],[detail['films'][oversized_film-1]])
                row=detail['over_limit'][0]
                self.assertEqual((row['facing'],row['group'],row['width'],row['height'],row['pixels']),
                                 ((oversized_film-1)//3,(oversized_film-1)%3,1536,1366,1536*1366))
                self.assertEqual(controls(cap), before)

    def test_constructor_refuses_policy_role_before_source_constructor(self):
        class DerivedCatalog(subject.SourceRenderCatalog):
            pass
        cases = [dict(plan_policy=object()), dict(max_contexts=8),
                 dict(max_contexts=32), dict(max_pixels=1024*1024-1),
                 dict(catalog_factory=DerivedCatalog)]
        with patch.object(base.Source, "__init__", side_effect=AssertionError("Source constructor reached")):
            for options in cases:
                with self.subTest(options=options), self.assertRaisesRegex(ValueError, "Original plan policy"):
                    capture(**options)
            with self.assertRaisesRegex(ValueError, "Original plan policy"):
                capture(original=False, plan_policy=planner.OriginalFacingGroupPlanner,
                        max_contexts=30, prepared=object())
            with self.assertRaisesRegex(ValueError, "default1Mi/original2Mi"):
                capture(original=False, max_pixels=2**21)

    def test_stream_rejects_partial_or_wrong_role_before_any_camera_work(self):
        cap = base.prepare_stream(capture())
        entry = next(iter(cap.entry_views))
        cap.restore_single = lambda: self.fail("Invalid request changed camera/scene")
        cap._boxes = lambda entries: self.fail("Invalid request measured geometry")
        cases = [dict(mode="hybrid1x", requested=None, plan_indices=None),
                 dict(mode="pbr2x", requested=[entry], plan_indices=None),
                 dict(mode="pbr2x", requested=None, plan_indices=(0,))]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, "complete source PBR2x"):
                cap._stream(lambda *args: None, encoded=False, **kwargs)
        old = cap.render_catalog
        class DerivedCatalog(subject.SourceRenderCatalog):
            pass
        cap.render_catalog = DerivedCatalog(cap)
        try:
            with self.assertRaisesRegex(ValueError, "complete source PBR2x"):
                cap.stream_fields(lambda *args: None)
        finally:
            cap.render_catalog = old

    def test_raw_borrowing_and_primary_failure_restore_camera_and_controls(self):
        for point in ("consumer", "renderer"):
            with self.subTest(point=point):
                cap = base.prepare_stream(capture())
                before = controls(cap)
                sentinel = RuntimeError("Owned primary "+point)
                count = []
                def consume(identity, rgba, depth, team, origin, metadata):
                    count.append(identity)
                    self.assertEqual(metadata["phase"], 96)
                    self.assertEqual(metadata["scale"], 2)
                    self.assertIs(type(origin), tuple)
                    for field in (rgba, depth, team):
                        self.assertFalse(field.flags.writeable)
                        self.assertTrue(field.base.flags.writeable)
                        with self.assertRaises(ValueError):
                            field.flat[0] = 1
                    raise sentinel
                if point == "renderer":
                    def fail(*args, **kwargs):
                        raise sentinel
                    cap._render_arm = fail
                try:
                    cap.stream_fields(consume)
                except RuntimeError as error:
                    self.assertIs(error, sentinel)
                else:
                    self.fail("Expected exact primary failure")
                self.assertEqual(len(count), 1 if point == "consumer" else 0)
                self.assertEqual(controls(cap), before)
                self.assertFalse(cap._closed)
                self.assertTrue(all(not light.hide_render for light in cap.source_lights))


if __name__ == "__main__":
    unittest.main()
