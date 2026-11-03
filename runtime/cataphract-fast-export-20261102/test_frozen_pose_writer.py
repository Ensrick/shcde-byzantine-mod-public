"""Case-history regression through production activation and write methods.

Owned native objects, material slots, context updates, scene-field snapshots and
libraries.write are named boundaries. No Blender, real library or render runs.
"""
import ast
from contextlib import contextmanager
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import frozen_pose as frozen


FAILED_REFERENCE = "58bec7c018590e03ef2bb6f53db0f2b64b9f8eca"
RELATIVE = "runtime/cataphract-fast-export-20261102/frozen_pose.py"


class OwnedID:
    """Only identity/name of a fixture-owned native Scene or Material."""
    def __init__(self, name, **values):
        self.name = name
        self.__dict__.update(values)


class OwnedMaterialSlot:
    """Native DATA fallback and independent OBJECT material binding boundary."""
    def __init__(self, data_material):
        self.link, self.data_material, self.object_material = "DATA", data_material, None

    @property
    def material(self):
        return self.data_material if self.link == "DATA" else self.object_material

    @material.setter
    def material(self, value):
        if self.link != "OBJECT":
            raise AssertionError("Production activate must bind its owned OBJECT slot")
        self.object_material = value


class WriterBoundary:
    """Build only the fields used by real FrozenPoseBuilder.activate/write."""
    def __init__(self, *, shared=False, unstable=False):
        self.events, self.writes = [], []
        self.field_reads, self.unstable = 0, unstable
        self.a, self.b = OwnedID("paint_A"), OwnedID("paint_B")
        self.original_material_names = (self.a.name, self.b.name)
        left = OwnedID("only_A", material_slots=[OwnedMaterialSlot(self.a)],
            hide_render=False, visible_camera=True)
        # Seven hidden slots reproduce the precise kind/count of 220509's
        # independently observed DATA-to-OBJECT receipt differences.
        right = OwnedID("only_B", material_slots=[OwnedMaterialSlot(self.b) for _ in range(7)],
            hide_render=False, visible_camera=True)
        view = NS(update=lambda: self.events.append("native.view_layer.update"))
        self.scene = OwnedID("owned_frozen_scene", view_layers=[view], objects=[left, right])

        @contextmanager
        def override(**values):
            if values != dict(scene=self.scene, view_layer=view):
                raise AssertionError("Only the owned fixture scene/view may be updated")
            self.events.append("native.context.enter")
            try:
                yield
            finally:
                self.events.append("native.context.exit")

        def native_write(path, roots, **kwargs):
            if roots != {self.scene, self.a, self.b}:
                raise AssertionError("Only declared owned Scene/material roots may be written")
            if kwargs != dict(fake_user=False, compress=True, path_remap="NONE"):
                raise AssertionError("Native writer contract changed")
            self.writes.append(dict(path=str(path), fields=self.snapshot()))
            self.events.append("native.libraries.write")
            Path(path).write_bytes(b"simulated native library boundary\n")

        self.builder = object.__new__(frozen.FrozenPoseBuilder)
        builder = self.builder
        builder.bpy = NS(context=NS(view_layer=view, temp_override=override),
            data=NS(libraries=NS(write=native_write)))
        builder.np, builder.scene = None, self.scene
        builder.owner = NS(preflight=lambda: self.events.append("owner.preflight"))
        builder.built, builder.native = True, dict(boundary="not native")
        builder.objects = {index: obj for index, obj in enumerate(self.scene.objects)}
        builder.materials = {1: self.a, 2: self.b}
        builder.canonicalization = []

        def binding(obj, mat):
            return dict(object=obj.name, materials=[mat.name] * len(obj.material_slots), visible_camera=True)

        builder.cases = (dict(A=(binding(left, self.a), binding(right, self.a)),
            B=(binding(left, self.b), binding(right, self.b))) if shared else
            dict(A=(binding(left, self.a),), B=(binding(right, self.b),)))
        # Same real production entry as build(): activate only its first case.
        builder.activate("A")

    def snapshot(self):
        return dict(objects={obj.name: dict(hide_render=obj.hide_render,
            visible_camera=obj.visible_camera,
            slots=[[slot.link, slot.material.name if slot.material else None] for slot in obj.material_slots])
            for obj in self.scene.objects}, images={})

    def scene_fields(self, bpy, np, scene):
        if bpy is not self.builder.bpy or np is not None or scene is not self.scene:
            raise AssertionError("Field reader must observe exact owned scene/API")
        self.field_reads += 1
        result = self.snapshot()
        if self.unstable:
            result["unstable_observation"] = self.field_reads
        return result

    def run(self, writer, root, stem):
        path = root / (stem + ".blend")
        with patch.object(frozen, "WORK_ROOT", root), patch.object(frozen, "scene_fields", self.scene_fields):
            return writer(self.builder, path)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        source = subprocess.check_output(["git", "-C", str(root), "show", FAILED_REFERENCE + ":" + RELATIVE],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=20)
        candidates = [node for owner in ast.parse(source).body
            if isinstance(owner, ast.ClassDef) and owner.name == "FrozenPoseBuilder"
            for node in owner.body if isinstance(node, ast.FunctionDef) and node.name == "write"]
        if len(candidates) != 1:
            raise AssertionError("Exact failed writer must be uniquely present")
        namespace = {}
        exec(compile(ast.Module(body=candidates, type_ignores=[]), FAILED_REFERENCE + ":" + RELATIVE, "exec"),
            vars(frozen), namespace)
        cls.failed_write = staticmethod(namespace["write"])

    def test_disjoint_case_old_writer_records_seven_stale_links_current_saved_and_aba_are_exact(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old = WriterBoundary()
            failed = old.run(self.failed_write, root, "old_disjoint")
            before = failed["case_fields"]["A"]["objects"]["only_B"]["slots"]
            after = failed["fields"]["objects"]["only_B"]["slots"]
            self.assertEqual(before, [["DATA", "paint_B"]] * 7)
            self.assertEqual(after, [["OBJECT", "paint_B"]] * 7)
            self.assertNotEqual(failed["fields"], failed["case_fields"]["A"])
            self.assertEqual(len(old.writes), 1)  # Old code writes inconsistent evidence.

            current = WriterBoundary()
            receipt = current.run(frozen.FrozenPoseBuilder.write, root, "new_disjoint")
            self.assertEqual(receipt["active_case"], "A")
            self.assertEqual(receipt["fields"], receipt["case_fields"]["A"])
            self.assertEqual(current.writes[0]["fields"], receipt["fields"])
            self.assertEqual(len(current.writes), 1)
            for key in ("A", "B", "A"):
                current.builder.activate(key)
                self.assertEqual(current.snapshot(), receipt["case_fields"][key])
            self.assertEqual((current.a.name, current.b.name), current.original_material_names)

    def test_shared_case_old_tiny_path_and_current_receipts_match(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old, current = WriterBoundary(shared=True), WriterBoundary(shared=True)
            left = old.run(self.failed_write, root, "old_shared")
            right = current.run(frozen.FrozenPoseBuilder.write, root, "new_shared")
            self.assertEqual(left["fields"], left["case_fields"]["A"])
            self.assertEqual(left["fields"], right["fields"])
            self.assertEqual(left["case_fields"], right["case_fields"])
            self.assertNotEqual(right["case_fields"]["A"], right["case_fields"]["B"])
            self.assertEqual((len(old.writes), len(current.writes)), (1, 1))

    def test_changing_field_witness_refuses_before_native_write_and_file_creation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old = WriterBoundary(shared=True, unstable=True)
            failed = old.run(self.failed_write, root, "old_unstable")
            self.assertNotEqual(failed["fields"], failed["case_fields"]["A"])
            self.assertEqual(len(old.writes), 1)
            current = WriterBoundary(shared=True, unstable=True)
            with self.assertRaisesRegex(RuntimeError, "^Frozen saved-case fields depend on activation history$"):
                current.run(frozen.FrozenPoseBuilder.write, root, "new_unstable")
            self.assertEqual(current.field_reads, 3)
            self.assertEqual(current.writes, [])
            self.assertFalse((root / "new_unstable.blend").exists())
            self.assertEqual(current.builder.active_case, "A")


if __name__ == "__main__":
    unittest.main()
