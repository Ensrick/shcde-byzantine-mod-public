"""Pure admission/ownership/math controls; these do not establish native BLAS reuse."""
import importlib.util
import math
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import camera_geometry_keeper as subject


IDENTITY = ((1., 0., 0., 0.), (0., 1., 0., 0.), (0., 0., 1., 3.), (0., 0., 0., 1.))


def item(pointer, **values):
    return NS(as_pointer=lambda: pointer, **values)


class ParkingTests(unittest.TestCase):
    def test_all_corners_behind_identity_and_rotated_camera(self):
        bounds = ((-11., -2., -5.), (2., 6., 17.))
        for theta in (0., .2, 1.57, 3.14):
            c, s = math.cos(theta), math.sin(theta)
            camera = ((c, 0., s, 30.), (0., 1., 0., -12.), (-s, 0., c, 5.), (0., 0., 0., 1.))
            location, depth = subject.parking_translation(bounds, camera, .1)
            self.assertLessEqual(depth, -1.099999)
            d = [-camera[i][2] for i in range(3)]
            for bits in range(8):
                actual = sum((bounds[(bits >> i) & 1][i]+location[i]-camera[i][3])*d[i] for i in range(3))
                self.assertLessEqual(actual, -1.099999)

    def test_large_asymmetric_bounds_are_centered_behind_camera(self):
        location, depth = subject.parking_translation(((1000., -3., -70.), (1200., 7., 30.)), IDENTITY, .1)
        self.assertEqual(location[:2], (-1100., -2.))
        self.assertAlmostEqual(depth, -1.1)

    def test_invalid_nonfinite_scaled_or_projective_camera_is_refused(self):
        cases = []
        for r, c, value in ((0, 0, 2.), (0, 1, .2), (3, 0, .1), (2, 2, float("nan"))):
            matrix = [list(v) for v in IDENTITY]
            matrix[r][c] = value
            cases.append(matrix)
        for matrix in cases:
            with self.subTest(matrix=matrix), self.assertRaises(RuntimeError):
                subject.parking_translation(((-1., -1., -1.), (1., 1., 1.)), matrix, .1)

    def test_bad_bounds_or_margin_refused(self):
        for bounds in ((((1., 0., 0.), (-1., 1., 1.))), (((0., 0., 0.), (1., float("inf"), 1.)))):
            with self.assertRaises(RuntimeError):
                subject.parking_translation(bounds, IDENTITY, .1)
        for clip, margin in ((0., 1.), (.1, .1), (float("nan"), 1.)):
            with self.assertRaises(RuntimeError):
                subject.parking_translation(((-1., -1., -1.), (1., 1., 1.)), IDENTITY, clip, margin)


class OwnershipTests(unittest.TestCase):
    def make(self):
        mesh = item(11, library=None, use_fake_user=False, use_extra_user=False, vertices=[1], users=1)
        camera = item(20, type="CAMERA", data=NS(type="ORTHO", clip_start=.1), matrix_world=IDENTITY)
        collection = item(30)
        scene = NS(objects=[camera], collection=collection)
        bpy = NS(data=NS(meshes=[mesh], objects=[]))
        return bpy, scene, camera, mesh

    def test_constructor_refuses_protected_or_repeated_or_fake_mesh_before_mutation(self):
        for fault in ("protected", "repeated", "fake", "foreign", "limit"):
            b, s, c, m = self.make()
            meshes, protected = [m], []
            if fault == "protected": protected = [11]
            if fault == "repeated": meshes *= 2
            if fault == "fake": m.use_fake_user = True
            if fault == "foreign": b.data.meshes = []
            if fault == "limit": meshes *= 257
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                subject.CameraGeometryKeepers(b, s, c, meshes, protected_meshes=protected, on_create=lambda ob: None)
            self.assertEqual(b.data.objects, [])

    def test_explicit_keeper_count_is_one_or_two_and_bounded_before_allocation(self):
        b, s, c, m = self.make()
        for copies in (0, 3, True, 1., "2"):
            with self.subTest(copies=copies), self.assertRaises(RuntimeError):
                subject.CameraGeometryKeepers(b, s, c, [m], protected_meshes=[],
                    on_create=lambda ob: None, keepers_per_mesh=copies)
        keeper = subject.CameraGeometryKeepers(b, s, c, [m], protected_meshes=[],
            on_create=lambda ob: None, keepers_per_mesh=2)
        self.assertEqual(keeper.bindings, (m, m))
        self.assertEqual(keeper.keepers_per_mesh, 2)
        self.assertEqual(b.data.objects, [])

    def live(self):
        b, s, c, m = self.make()
        keeper = subject.CameraGeometryKeepers(b, s, c, [m], protected_meshes=[], on_create=lambda ob: None)
        loc, depth = subject.parking_translation(((-1., -1., 0.), (1., 1., 0.)), IDENTITY, .1)
        matrix = ((1., 0., 0., loc[0]), (0., 1., 0., loc[1]), (0., 0., 1., loc[2]), (0., 0., 0., 1.))
        ob = item(40, data=m, library=None, use_fake_user=False, use_extra_user=False, parent=None,
                  modifiers=[], constraints=[], users_collection=(s.collection,), users=1,
                  material_slots=[NS(link="DATA")], hide_render=False, matrix_world=matrix,
                  **{k: k == "visible_camera" for k in subject.VISIBILITY})
        m.users = 2
        b.data.objects = [ob]
        keeper.objects = [ob]
        keeper.records = [dict(bounds=[[-1., -1., 0.], [1., 1., 0.]])]
        return keeper, b, s, c, m, ob

    def test_validates_camera_only_owned_parked_data(self):
        keeper, *_ = self.live()
        self.assertTrue(keeper.validate()["complete"])
        self.assertFalse(keeper.validate()["native_geometry_retention_proven"])

    def test_changed_visibility_transform_camera_owner_mesh_or_material_refused(self):
        for fault in ("secondary", "transform", "camera", "object_owner", "mesh_owner", "material"):
            keeper, b, s, c, m, ob = self.live()
            if fault == "secondary": ob.visible_shadow = True
            if fault == "transform": ob.matrix_world = IDENTITY
            if fault == "camera": c.matrix_world = tuple(tuple(v+(1. if j == 3 and i == 2 else 0.) for j, v in enumerate(r)) for i, r in enumerate(IDENTITY))
            if fault == "object_owner": ob.users = 2
            if fault == "mesh_owner": m.users = 3
            if fault == "material": ob.material_slots[0].link = "OBJECT"
            with self.subTest(fault=fault), self.assertRaises(RuntimeError): keeper.validate()

    def test_close_refuses_foreign_ownership_before_any_removal(self):
        keeper, b, s, c, m, ob = self.live()
        ob.users = 2
        with self.assertRaises(RuntimeError): keeper.close()
        self.assertEqual(keeper.objects, [ob])
        self.assertFalse(keeper.closed)

    def test_close_removes_only_keeper_and_restores_derived_users(self):
        keeper, b, s, c, m, ob = self.live()
        class Objects(list):
            def remove(self, value, *, do_unlink):
                self.asserted = value is ob and do_unlink
                super().remove(value)
                m.users -= 1
        b.data.objects = Objects([ob])
        self.assertTrue(keeper.close()["mesh_users_restored"])
        self.assertTrue(b.data.objects.asserted)
        self.assertTrue(keeper.close()["already_closed"])
        self.assertEqual(m.users, 1)

    def test_two_copies_require_both_owners_and_retire_both_before_mesh_release(self):
        import copy
        keeper, b, s, c, m, ob = self.live()
        keeper.keepers_per_mesh, keeper.bindings = 2, (m, m)
        duplicate = copy.copy(ob)
        duplicate.as_pointer = lambda: 41
        keeper.objects.append(duplicate)
        keeper.records.append(copy.deepcopy(keeper.records[0]))
        b.data.objects.append(duplicate)
        m.users = 3
        result = keeper.validate()
        self.assertEqual((result["objects"], result["meshes"], result["keepers_per_mesh"]), (2, 1, 2))
        m.users = 2
        with self.assertRaisesRegex(RuntimeError, "owner"): keeper.validate()
        m.users = 3
        class Objects(list):
            def remove(self, value, *, do_unlink):
                assert value in (ob, duplicate) and do_unlink
                super().remove(value)
                m.users -= 1
        b.data.objects = Objects([ob, duplicate])
        self.assertEqual(keeper.close()["removed"], 2)
        self.assertEqual(m.users, 1)

    def test_two_copy_partial_build_close_counts_actual_created_objects(self):
        keeper, b, s, c, m, ob = self.live()
        keeper.keepers_per_mesh, keeper.bindings = 2, (m, m)
        # One created object and its known reference are valid partial state;
        # validate() refuses full success but close() must safely retire it.
        with self.assertRaisesRegex(RuntimeError, "Complete"): keeper.validate()
        class Objects(list):
            def remove(self, value, *, do_unlink):
                assert value is ob and do_unlink
                super().remove(value)
                m.users -= 1
        b.data.objects = Objects([ob])
        self.assertEqual(keeper.close()["removed"], 1)
        self.assertEqual(m.users, 1)


class ProbeTests(unittest.TestCase):
    def test_cold_probe_import_has_no_blender_or_numpy_import(self):
        script = "import runpy,sys;runpy.run_path(sys.argv[1],run_name='cold_probe');assert 'bpy' not in sys.modules and 'numpy' not in sys.modules"
        result = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(HERE/"geometry_keeper_probe.py")], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_exact_four_fields_refuse_even_one_bit_change(self):
        import numpy as np
        import geometry_keeper_probe as probe
        left = {k: np.zeros((2, 3, 4 if k == "Combined" else 1), np.float32)
                for k in ("Combined", "CAT_API_Z", "CAT_API_TEAM", "CAT_API_WEIGHT")}
        self.assertTrue(all(r["bit_changes"] == 0 for r in probe.qualify_fields(left, left, np).values()))
        for field in left:
            right = {k: v.copy() for k, v in left.items()}
            right[field].flat[0] = np.nextafter(np.float32(0), np.float32(1))
            with self.subTest(field=field), self.assertRaises(RuntimeError): probe.qualify_fields(left, right, np)

    def test_diagnostic_continuation_preserves_raw_FAIL_and_default_still_stops(self):
        import numpy as np
        import geometry_keeper_probe as probe
        left = {k: np.zeros((2, 3, 4 if k == "Combined" else 1), np.float32)
                for k in ("Combined", "CAT_API_Z", "CAT_API_TEAM", "CAT_API_WEIGHT")}
        right = {k: v.copy() for k, v in left.items()}
        right["Combined"][0, 0, 0] = np.nextafter(np.float32(0), np.float32(1))
        for collect in (False, True):
            fixture = probe.KeeperFixture.__new__(probe.KeeperFixture)
            fixture.np, fixture.collect_after_raw_mismatch = np, collect
            fixture.result = dict(raw_float_comparisons=[], strict_raw_float_failures=[])
            fixture.at = lambda stage: fixture.result.update(stage=stage)
            if collect:
                result = fixture.compare(left, right, "control")
                self.assertFalse(result["exact"])
            else:
                with self.assertRaisesRegex(RuntimeError, "strict refusal"):
                    fixture.compare(left, right, "control")
            self.assertEqual(fixture.result["strict_raw_float_failures"], ["control"])
            self.assertFalse(fixture.result["raw_float_comparisons"][0]["exact"])
            self.assertEqual(fixture.result["raw_float_comparisons"][0]["fields"]["Combined"]["bit_changes"], 1)

    def test_semantic_digest_preserves_values_and_refuses_nonfinite_input(self):
        import geometry_keeper_probe as probe
        self.assertEqual(probe.semantic_digest(dict(camera=3., seed=0)),
                         probe.semantic_digest(dict(seed=0, camera=3.)))
        self.assertNotEqual(probe.semantic_digest(dict(camera=3., seed=0)),
                            probe.semantic_digest(dict(camera=4., seed=0)))
        with self.assertRaises(ValueError):
            probe.semantic_digest(dict(camera=float("nan")))


class ActivationTests(unittest.TestCase):
    class Visibility:
        def __init__(self):
            self.__dict__.update(hide_render=False, _writes=[],
                **{name: True for name in subject.VISIBILITY})

        def __setattr__(self, name, value):
            self._writes.append((name, value))
            object.__setattr__(self, name, value)

    def test_ray_flags_all_six_per_object_and_no_hide_or_equal_writes(self):
        import geometry_keeper_probe as probe
        first, second = self.Visibility(), self.Visibility()
        initial = probe.activate_geometry(first, second, "A", "ray-flags")
        self.assertEqual(set(initial["writes"]), {"second."+n for n in subject.VISIBILITY})
        counts = []
        for state in ("A", "B", "A", "A", "B", "A"):
            row = probe.activate_geometry(first, second, state, "ray-flags")
            counts.append(len(row["writes"]))
            self.assertTrue(all(getattr(first, n) is (state == "A") for n in subject.VISIBILITY))
            self.assertTrue(all(getattr(second, n) is (state == "B") for n in subject.VISIBILITY))
        self.assertEqual(counts, [0, 12, 12, 0, 12, 12])
        self.assertFalse(any(k == "hide_render" for ob in (first, second) for k, v in ob._writes))

    def test_historical_hide_arm_preserves_even_equal_setter_calls(self):
        import geometry_keeper_probe as probe
        first, second = self.Visibility(), self.Visibility()
        for state in ("A", "B", "A", "A"):
            row = probe.activate_geometry(first, second, state, "hide")
            self.assertEqual(row["writes"], ["first.hide_render", "second.hide_render"])
        self.assertEqual(first._writes, [("hide_render", False), ("hide_render", True),
                                        ("hide_render", False), ("hide_render", False)])
        self.assertEqual(second._writes, [("hide_render", True), ("hide_render", False),
                                         ("hide_render", True), ("hide_render", True)])

    def test_changed_only_setter_checks_bool_type_and_actual_readback(self):
        import geometry_keeper_probe as probe
        obj = self.Visibility()
        self.assertFalse(probe.set_changed_bool(obj, "hide_render", False))
        self.assertEqual(obj._writes, [])
        self.assertTrue(probe.set_changed_bool(obj, "hide_render", True))
        self.assertEqual(obj._writes, [("hide_render", True)])
        for name, value in (("hide_render", 1), ("location", False)):
            with self.subTest(name=name, value=value), self.assertRaises(RuntimeError):
                probe.set_changed_bool(obj, name, value)
        class Ignored:
            @property
            def hide_render(self): return False
            @hide_render.setter
            def hide_render(self, value): pass
        with self.assertRaisesRegex(RuntimeError, "read back"):
            probe.set_changed_bool(Ignored(), "hide_render", True)

    def test_invalid_mode_state_or_hidden_original_refuses_before_ray_changes(self):
        import geometry_keeper_probe as probe
        for state, mode, hidden in (("C", "ray-flags", False), ("A", "bad", False), ("A", "ray-flags", True)):
            first, second = self.Visibility(), self.Visibility()
            first.__dict__["hide_render"] = hidden
            with self.subTest(state=state, mode=mode, hidden=hidden), self.assertRaises(RuntimeError):
                probe.activate_geometry(first, second, state, mode)
            self.assertEqual(first._writes+second._writes, [])


if __name__ == "__main__":
    unittest.main()
