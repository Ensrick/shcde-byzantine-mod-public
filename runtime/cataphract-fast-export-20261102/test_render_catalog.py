"""Pure catalog boundary controls; no Blender/native render is emulated."""
from dataclasses import FrozenInstanceError
from types import SimpleNamespace as NS
import unittest

from render_catalog import SourceRenderCatalog


class Pointer:
    def __init__(self, number): self.number = number
    def as_pointer(self): return self.number


def fixture():
    material = Pointer(42)
    case = dict(objects={"z", "a"}, role="core", groups=dict(a="core", z="horse"),
                slots=dict(a=[material], z=[None]))
    calls = []
    cap = NS(phase=96, base_cases=dict(first=case), clones=dict(a=Pointer(1), z=Pointer(2)))
    cap.tile_material = lambda entry, value: (calls.append((entry, value)) or value, None)
    cap._coordinate_attributes = lambda name, mesh, case: calls.append((name, mesh, case))
    cap._reset_transform = lambda obj, name: calls.append((obj, name))
    return cap, SourceRenderCatalog(cap), calls


class SourceCatalogTests(unittest.TestCase):
    def test_prepare_does_not_allocate_or_prepare_materials(self):
        cap, catalog, calls = fixture()
        catalog.prepare_pose()
        self.assertEqual(calls, [])
        self.assertEqual(catalog.borrowed_ids(), dict(objects=set(), meshes=set()))
        pieces = catalog.pieces("first", "first__face_3")
        self.assertEqual([p.key for p in pieces], ["a", "z"])
        self.assertEqual([p.camera_visible for p in pieces], [True, False])
        self.assertEqual(calls, [("first__face_3", cap.base_cases["first"]["slots"]["a"][0])])
        self.assertEqual(pieces[0].logical_assignments, (("a", (42,)),))
        self.assertEqual(pieces[1].materials, (None,))
        with self.assertRaises(FrozenInstanceError): pieces[0].key = "mutated"

    def test_coordinate_and_transform_calls_retain_original_source_semantics(self):
        cap, catalog, calls = fixture(); catalog.prepare_pose()
        piece = catalog.pieces("first", "entry")[0]; calls.clear()
        mesh, obj = object(), object()
        catalog.prepare_mesh(piece, mesh, cap.base_cases["first"])
        catalog.reset_transform(obj, piece)
        self.assertEqual(calls, [("a", mesh, cap.base_cases["first"]), (obj, "a")])

    def test_pose_boundary_and_closed_catalog_refuse_stale_views(self):
        cap, catalog, calls = fixture()
        with self.assertRaises(RuntimeError): catalog.pieces("first", "entry")
        catalog.prepare_pose()
        with self.assertRaises(RuntimeError): catalog.prepare_pose()
        cap.phase = 97
        with self.assertRaisesRegex(RuntimeError, "snapshot boundary"): catalog.pieces("first", "entry")
        catalog.release_pose(); catalog.prepare_pose()
        self.assertEqual(catalog.phase, 97)
        self.assertTrue(catalog.close()["complete"])
        with self.assertRaises(RuntimeError): catalog.prepare_pose()


if __name__ == "__main__": unittest.main()
