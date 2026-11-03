"""Bounded pool/source lifecycle controls; fake Blender, actual planner/codec.

RNA decomposition, native shader/compositor output and RAM are not emulated.
The owning Root must run the finite actual controls before any qualification.
"""
import ast
import copy
import gc
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import weakref

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from native_packet import encode
from test_view_batch import FakeMatrix, view


class Material:
    def __init__(self, pointer):
        self.pointer = pointer
        self.node_tree = NS(nodes=[])
    def as_pointer(self):
        return self.pointer


class Polygons:
    def __len__(self):
        return 2
    def foreach_get(self, name, out):
        assert name == "material_index"
        out[:] = [0, 0]


class Mesh:
    count = 100
    def __init__(self):
        Mesh.count += 1
        self.pointer, self.users = Mesh.count, 0
        self.materials, self.polygons = [Material(1)], Polygons()
        self.uvs, self.normals = [(.2, .7)], [(0., 0., 1.)]
    def as_pointer(self):
        return self.pointer
    def copy(self):
        result = Mesh()
        result.materials = self.materials.copy()
        result.uvs, result.normals = self.uvs.copy(), self.normals.copy()
        return result


class Object:
    created = 0
    def __init__(self, mesh=None):
        Object.created += 1
        self.pointer, self._data = Object.created, None
        self.name, self.type, self.hide_render = "owned", "MESH", True
        self.parent, self.constraints, self.rotation_mode = None, [], "XYZ"
        self.location = self.rotation_euler = self.delta_location = self.delta_rotation_euler = (0., 0., 0.)
        self.scale = self.delta_scale = (1., 1., 1.)
        self.rotation_quaternion = self.delta_rotation_quaternion = (1., 0., 0., 0.)
        self.rotation_axis_angle = (0., 0., 1., 0.)
        self.matrix_world = np.eye(4)
        self.data = mesh
    def as_pointer(self):
        return self.pointer
    @property
    def data(self):
        return self._data
    @data.setter
    def data(self, value):
        if self._data is not None:
            self._data.users -= 1
        self._data = value
        if value is not None:
            value.users += 1
        self.material_slots = [NS(link="OBJECT", material=material) for material in value.materials] if value else []
    def copy(self):
        result = Object(self.data)
        result.matrix_world = self.matrix_world.copy()
        return result


removed = []
def remove_mesh(mesh):
    assert mesh.users == 0
    removed.append(mesh.as_pointer())


class Source:
    facing = view.SelectiveCapture.facing
    def __init__(self, item, scratch, *, selected=None, prepared=None):
        self.scratch, self.prepared = Path(scratch), prepared
        self.mask_mode = "native"
        self.native_cfg = dict(canvas=dict(width=64, height=64, pivot_px=[32, 24]), px_per_m=10.)
        self.cfg = dict(canvas=dict(width=128, height=128, pivot_px=[64, 48]), px_per_m=20.)
        self.cam = NS(W=128, H=128, px=64, py=48, ppm=20., pivot_check=[64., 48.],
            cam=NS(data=NS(ortho_scale=6.4, clip_end=60.), matrix_world=np.eye(4)))
        self.cam.info = lambda: dict(canvas=[self.cam.W, self.cam.H])
        self.s = NS(render=NS(engine="CYCLES", threads=2, resolution_x=128, resolution_y=128,
            use_border=False, use_crop_to_border=False, border_min_x=0., border_max_x=1.,
            border_min_y=0., border_max_y=1.), objects=[])
        self.clones, self.tiles, self.tile_geometry, self.coordinates, self.rows = {}, {}, {}, {}, []
        self.sources = {"body": Object(Mesh())}
        self.cases = {key: dict(role="horse", objects={"body"}, groups=dict(body="horse"),
            slots=dict(body=[Material(1)]), advance=None) for key in selected or ()}
        self.phase, self.face, self.maximum = None, None, 0.
    def verify(self):
        return dict(fake_native_boundary=True)
    def material(self, source):
        return source


class FullSource(Source):
    def __init__(self, item, scratch, *, prepared):
        super().__init__(item, scratch, prepared=prepared, selected=pool.inventory_cases())
        self.cases.update({"shadow_"+str(i): next(iter(self.cases.values())) for i in range(4)})


class Stage:
    @staticmethod
    def snapshot(cap, frame):
        assert not cap.clones and not cap.tiles and not cap.tile_geometry
        cap.clones = {name: Object(ob.data.copy()) for name, ob in cap.sources.items()}
        cap.matrices = {name: ob.matrix_world.copy() for name, ob in cap.clones.items()}
        cap.phase, cap.face = frame, None
        cap.coordinate_matrices = {}


def restore_single(cap):
    for objects in cap.tiles.values():
        for obj in objects.values():
            obj.hide_render = True
    for lights in cap.tile_lights.values():
        for light in lights:
            light.hide_render = True
    for light in cap.source_lights:
        light.hide_render = False
    cap.cam.cam.data.ortho_scale = max(cap.cam.W, cap.cam.H)/cap.cam.ppm
    cap.cam.cam.data.clip_end = cap.original_clip_end
    cap.s.render.resolution_x, cap.s.render.resolution_y = cap.cam.W, cap.cam.H


fake_bpy = NS(data=NS(images=None, objects=NS(), meshes=NS(remove=remove_mesh)))
fake_bpy.data.objects = {name: NS(matrix_world=np.eye(4), hide_render=False)
                         for name in ("Sprite_Key", "Sprite_Fill")}
tiled = NS(tile_material=lambda cap, key, material: (material, None), restore_single=restore_single)
staged = NS(StagedNativeCapture=Stage,
            efficient=NS(speed_capture=NS(cache=NS(frozen=NS(TiledCapture=tiled)))))
spec = importlib.util.spec_from_file_location("bounded_pool_under_test", HERE/"hybrid_batch.py")
pool = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {"bpy": fake_bpy, "mathutils": NS(Matrix=FakeMatrix),
    "view_batch": view, "selective": NS(SelectiveCapture=Source, staged=staged),
    "assembly_probe": NS(full_capture_class=lambda _: FullSource), "native_mask": NS(copy_mask=lambda m: None)}):
    spec.loader.exec_module(pool)


def capture(directory="unused", **kwargs):
    return pool.create_capture({}, directory, encoder=encode, **kwargs)


def prepare_stream(cap, *, fail_render=False):
    cap.snapshot(96)
    cap.fields = NS(mute=False)
    cap._field_layout = lambda saved=None: ("original",) if saved is None else saved
    cap._boxes = lambda entries: {entry: (10, 10, 6, 6) for entry in entries}
    cap.previous, cap.stage_calls = [], []
    def stage(entries):
        gc.collect()
        assert not any(ref() is not None for ref in cap.previous), "Prior plan raster survived into next pool"
        cap.stage_calls.append(tuple(entries))
        while len(cap._slots) < len(entries):
            cap._slots.append(dict(objects=[NS(hide_render=True)], lights=[]))
    cap._stage_pool = stage
    def render(plan, boxes, arm, active):
        if fail_render:
            raise RuntimeError("Synthetic render failure")
        result = {}
        for entry, _, _ in plan.placements:
            rgba = np.zeros((6, 6, 4), np.float32)
            rgba[1:5, 1:5] = [.2, .3, .4, 1]
            record = dict(rgba=rgba, origin=(10, 10))
            if arm != "color1x":
                record.update(depth=np.full((6, 6), 5., np.float32), team=rgba[:, :, 3]*.4)
            result[entry] = record
        cap.previous = [weakref.ref(array) for record in result.values()
                        for array in record.values() if isinstance(array, np.ndarray)]
        return result, dict(arm=arm, width=plan.width, height=plan.height, entries=len(plan.placements))
    cap._render_arm = render
    return cap


class PoolTests(unittest.TestCase):
    def test_fresh_import_establishes_native_path_before_mask_helper(self):
        tree = ast.parse((HERE/"hybrid_batch.py").read_text(encoding="utf-8"))
        imports = [node.module for node in tree.body if isinstance(node, ast.ImportFrom)]
        self.assertLess(imports.index("selective"), imports.index("native_mask"))

    def test_constructor_and_native_snapshot_allocate_no_case_face_tile_objects(self):
        cap = capture()
        self.assertEqual((len(cap.base_cases), len(cap.entry_views)), (10, 80))
        self.assertEqual(cap._slots, [])
        cap.snapshot(96)
        self.assertEqual(len(cap.clones), 1)
        self.assertEqual(cap.tile_geometry, {})
        self.assertEqual(cap.tiles, {})
        self.assertEqual(cap._slots, [])

    def test_explicit_full_native_constructor_preserves_shadow_metadata_but_streams74(self):
        cap = capture(full_inventory=True, prepared=dict(refs={}, donors={}))
        self.assertIsInstance(cap, FullSource)
        self.assertEqual((len(cap.cases), len(cap.base_cases), len(cap.entry_views)), (78, 74, 592))
        self.assertEqual(cap._slots, [])
        with self.assertRaises(ValueError):
            capture(full_inventory=True, selected=pool.DEFAULT_CASES, prepared={})

    def test_native_film_context_encoder_bounds_reject_before_source_construction(self):
        for values in (dict(max_contexts=33), dict(max_contexts=True), dict(max_pixels=1024*1024+1),
                       dict(max_pixels=0), dict(tile_width=8192), dict(encoder=None)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                pool.create_capture({}, "unused", **{"encoder": encode, **values})

    def test_streams_all80_without_prior_plan_arrays_or_per_plan_slot_growth(self):
        cap = prepare_stream(capture(max_contexts=3, tile_width=64))
        rows = []
        result = cap.stream_views(lambda case, face, packet, info, fields, extras:
            rows.append((case, face, packet[:4], info["origin"], extras["representation"])))
        self.assertEqual(len(rows), 80)
        self.assertEqual({(r[0], r[1]) for r in rows}, set(cap.entry_views.values()))
        self.assertTrue(all(r[2:] == (b"CLY1", [10, 10], "pbr2x") for r in rows))
        self.assertLessEqual(len(cap._slots), 3)
        self.assertTrue(all(len(entries) <= 3 for entries in cap.stage_calls))
        self.assertEqual(result["views"], 80)
        gc.collect()
        self.assertFalse(any(ref() is not None for ref in cap.previous))

    def test_preflight_refuses_film_before_pool_objects_and_render(self):
        cap = prepare_stream(capture(max_pixels=64*32, tile_width=64))
        cap._boxes = lambda entries: {entry: (10, 10, 40, 40) for entry in entries}
        with self.assertRaises(ValueError):
            cap.stream_views(lambda *args: self.fail("No output permitted"))
        self.assertEqual(cap.stage_calls, [])
        self.assertEqual(cap._slots, [])

    def test_render_failure_restores_pixel_camera_field_layout_and_source_light_state(self):
        cap = prepare_stream(capture(), fail_render=True)
        before = copy.deepcopy(cap.cfg), vars(cap.s.render).copy(), cap.cam.cam.data.ortho_scale
        with self.assertRaisesRegex(RuntimeError, "Synthetic render"):
            cap.stream_views(lambda *args: None)
        self.assertEqual((cap.cfg, vars(cap.s.render), cap.cam.cam.data.ortho_scale), before)
        self.assertFalse(cap.fields.mute)
        self.assertTrue(all(not light.hide_render for light in cap.source_lights))

    def test_nearest_crop_respects_odd_global_origins_and_actual_high_alpha(self):
        low = np.array([[[.1, .2, .3, .5], [.4, .1, .2, 1.]]], np.float32)
        high = np.ones((2, 3, 4), np.float32)
        high[:, :, 3] = .25
        result = pool.nearest_crop(dict(rgba=low, origin=(2, 1)), dict(rgba=high, origin=(5, 2)))
        np.testing.assert_array_equal(result[:, :, 3], high[:, :, 3])
        np.testing.assert_allclose(result[0, 0, :3], [.05, .1, .15])
        np.testing.assert_allclose(result[0, 1:, :3], [[.1, .025, .05]]*2)

    def test_geometry_control_prepares_inactive_data_clones_then_restores_exact_bindings(self):
        cap = capture()
        cap.snapshot(96)
        slot = cap.clones["body"].material_slots[0]
        material = slot.material
        slot.link = "DATA"
        with self.assertRaisesRegex(RuntimeError, "injected body"):
            with cap._clone_object_bindings():
                self.assertEqual(slot.link, "OBJECT")
                slot.material = Material(900)
                raise RuntimeError("injected body")
        self.assertEqual(slot.link, "DATA")
        self.assertIs(slot.material, material)

    def test_real_pool_staging_reuses_objects_and_complete_mesh_across_views(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = dict(objects=[], keys={}, collection=NS(objects=NS(link=lambda ob: None)), lights=[])
        cap._slots.append(slot)
        cap._ensure_slots = lambda count: self.assertEqual(count, 1)
        keys = list(cap.entry_views)
        cap._stage_pool([keys[0]])
        first, mesh = slot["objects"][0], slot["objects"][0].data
        self.assertEqual(mesh.uvs, cap.clones["body"].data.uvs)
        self.assertEqual(mesh.normals, cap.clones["body"].data.normals)
        self.assertEqual(first.material_slots[0].link, "DATA")
        cap._stage_pool([keys[7]])
        self.assertIs(slot["objects"][0], first)
        self.assertIs(slot["objects"][0].data, mesh)
        self.assertEqual(len(cap.tile_geometry), 1)

    def test_mesh_cache_refuses_external_users_and_preserves_source_meshes(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        source = cap.clones["body"]
        colors = [Material(1)]
        mesh = cap._mesh((source.data.as_pointer(), (1,)), source, colors)
        mesh.users = 1
        with self.assertRaisesRegex(RuntimeError, "external users"):
            cap._release_meshes()
        self.assertNotIn(source.data.as_pointer(), removed)
        mesh.users = 0
        cap._release_meshes()
        source.data.copy = lambda: source.data
        with self.assertRaisesRegex(RuntimeError, "new unused"):
            cap._mesh((9999, (1,)), source, colors)

    def test_real_render_arm_preserves_facing_transform_compact_fields_and_no_raw_z(self):
        with tempfile.TemporaryDirectory() as directory:
            cap = capture(directory, selected=["horse_Bay"], max_contexts=1, tile_width=64)
            cap.snapshot(96)
            obj = Object(cap.clones["body"].data.copy())
            obj.material_slots[0].link = "DATA"
            light = NS(hide_render=True, matrix_world=np.eye(4))
            cap._slots = [dict(objects=[obj], lights=[light])]
            cap.tiles, cap.tile_lights = {0: {"body": obj}}, {0: [light]}
            cap.s.cycles = NS(device="GPU", samples=64, use_denoising=False, use_adaptive_sampling=False)
            cap.cam.right, cap.cam.up, cap.cam.d = np.array([1., 0, 0]), np.array([0., 1, 0]), np.array([0., 0, 1.])
            cap.out = NS(file_slots=[NS(path="")])
            cap.fields = NS(file_slots=[NS(path="") for _ in range(3)], mute=True)
            entry = next(iter(cap.entry_views))
            boxes = {entry: (10, 12, 6, 6)}
            plan = view.plan_batches(boxes, width=64, max_pixels=1024)[0]
            rgba = np.zeros((plan.height, plan.width, 4), np.float32)
            _, px, py = plan.placements[0]
            rgba[py+1:py+5, px+1:px+5] = [.2, .3, .4, 1.]
            weight = rgba[:, :, 3].copy()
            values = NS(rgba=rgba, aid=weight*5, weight=weight, team=weight*.4)
            def render():
                for name in ("rgba", "zaid", "team", "weight"):
                    (Path(directory)/("current_"+name+"_0096.exr")).write_bytes(b"fake native field")
            def read_native(paths, extent):
                self.assertEqual(set(paths), {"rgba", "zaid", "team", "weight"})
                self.assertEqual(extent, (plan.width, plan.height))
                for path in paths.values():
                    path.unlink()
                return values
            cap.reader = NS(read_native=read_native)
            events = []
            cap.stage = lambda name, **metadata: events.append(name)
            runtime = NS(context=NS(view_layer=NS(update=lambda: None)), ops=NS(render=NS(render=render)))
            with patch.object(pool, "bpy", runtime):
                result, report = cap._render_arm(plan, boxes, "pbr2x", {entry: 0})
            expected = FakeMatrix.Translation(view.tile_translation(cap.cam, boxes[entry], (px, py),
                (plan.width, plan.height), 0.))@cap._native_face_matrices[0]["body"]
            np.testing.assert_array_equal(obj.matrix_world, expected)
            fields = result[entry]
            np.testing.assert_array_equal(fields["depth"][1:5, 1:5], 5.)
            np.testing.assert_array_equal(fields["team"][1:5, 1:5], np.float32(.4))
            self.assertEqual(fields["origin"], (10, 12))
            self.assertEqual(events, ["pre_render", "post_render", "after_field_read"])
            self.assertFalse(list(Path(directory).glob("current_z_*")))
            self.assertIn("read_and_crop_seconds", report)


if __name__ == "__main__":
    unittest.main()
