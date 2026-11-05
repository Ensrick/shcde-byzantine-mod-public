"""Pure ownership records and worker-gate controls; no Blender or renderer."""
import ast
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("mesh_ownership_candidate", HERE/"mesh_ownership_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class Mesh:
    def __init__(self, pointer=10, users=0):
        self.pointer, self.users = pointer, users
        self.name, self.use_fake_user = "owned_mesh", False
    def as_pointer(self):
        return self.pointer


class Object:
    """Controlled actual-RNA contract: None is ignored for existing MESH data."""
    def __init__(self, pointer, data, kind="MESH"):
        self.pointer, self._data, self.type = pointer, None, kind
        self.name = "object_"+str(pointer)
        self.data = data
    def as_pointer(self):
        return self.pointer
    @property
    def data(self):
        return self._data
    @data.setter
    def data(self, value):
        if value is None and self.type != "EMPTY":
            return
        if self._data is not None:
            self._data.users -= 1
        self._data = value
        if value is not None:
            value.users += 1


class OwnershipProbeTests(unittest.TestCase):
    def test_object_inventory_stops_at_first_over_limit_without_materializing_tail(self):
        consumed = []
        def objects():
            for ordinal in range(50002):
                consumed.append(ordinal)
                yield None
            raise AssertionError("Unbounded object tail consumed")
        with self.assertRaisesRegex(RuntimeError, "bounds"):
            probe.ownership([], objects(), {})
        self.assertEqual(len(consumed), 50001)

    def test_mesh_inventory_stops_at_first_over_limit_without_materializing_tail(self):
        consumed = []
        def meshes():
            for ordinal in range(4098):
                consumed.append(ordinal)
                yield None
            raise AssertionError("Unbounded mesh tail consumed")
        with self.assertRaisesRegex(RuntimeError, "bounds"):
            probe.ownership(meshes(), [], {})
        self.assertEqual(len(consumed), 4097)

    def test_ignored_none_retains_exact_pool_owners_without_inventing_external_actor(self):
        mesh = Mesh()
        objects = [Object(1, mesh), Object(2, mesh)]
        for obj in objects:
            obj.data = None
        result = probe.ownership([mesh], objects, {1: dict(slot=0, ordinal=0), 2: dict(slot=1, ordinal=0)})[0]
        self.assertEqual(result["users"], 2)
        self.assertEqual(result["object_owner_count"], 2)
        self.assertEqual(result["users_minus_object_owners"], 0)
        self.assertTrue(all(owner["classification"] == "pool_slot" for owner in result["owners"]))

    def test_valid_empty_mesh_parking_releases_cached_users_without_changing_object_ids(self):
        cached, sentinel = Mesh(10), Mesh(11)
        objects = [Object(1, cached), Object(2, cached)]
        for obj in objects:
            obj.data = sentinel
        result = probe.ownership([cached, sentinel], objects, {1: dict(slot=0), 2: dict(slot=1)})
        self.assertEqual([row["users"] for row in result], [0, 2])
        self.assertEqual([obj.as_pointer() for obj in objects], [1, 2])
        self.assertEqual([obj.type for obj in objects], ["MESH", "MESH"])

    def test_nonpool_and_protected_users_are_named_and_counted_before_deletion(self):
        mesh = Mesh()
        objects = [Object(1, mesh), Object(2, mesh), Object(3, mesh)]
        result = probe.ownership([mesh], objects, {1: dict(slot=0)}, protected_objects={2}, protected_meshes={10})[0]
        self.assertEqual([row["classification"] for row in result["owners"]],
                         ["pool_slot", "protected_object", "nonpool_object"])
        self.assertTrue(result["protected_mesh"])
        self.assertEqual(result["users"], 3)

    def test_unexplained_user_count_is_exposed_instead_of_assumed_to_be_an_object(self):
        mesh = Mesh(users=1)
        mesh.use_fake_user = True
        result = probe.ownership([mesh], [], {})[0]
        self.assertEqual(result["users_minus_object_owners"], 1)
        self.assertEqual(result["owners"], [])
        self.assertTrue(result["use_fake_user"])

    def test_original_factory_data_and_noasset_worker_bounds_are_not_mutated(self):
        mesh = Mesh()
        obj = Object(1, mesh)
        before = obj.data, mesh.users
        probe.ownership([mesh], [obj], {}, protected_objects={1}, protected_meshes={10})
        self.assertEqual((obj.data, mesh.users), before)
        with self.assertRaisesRegex(RuntimeError, "bounds"):
            probe.ownership([mesh]*4097, [obj], {})

    def test_start_gate_precedes_bpy_and_no_render_or_scene_load_save_exists(self):
        tree = ast.parse((HERE/"mesh_ownership_probe.py").read_text(encoding="utf-8"))
        top = {a.name for node in tree.body if isinstance(node, ast.Import) for a in node.names}
        self.assertNotIn("bpy", top)
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        gate = next(i for i, node in enumerate(main.body) if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name) and node.value.func.id == "await_start")
        heavy = next(i for i, node in enumerate(main.body) if isinstance(node, ast.Import)
                     and any(alias.name == "bpy" for alias in node.names))
        self.assertLess(gate, heavy)
        called = {node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Attribute)}
        self.assertTrue(called.isdisjoint({"render", "open_mainfile", "save_mainfile", "save_as_mainfile"}))


if __name__ == "__main__":
    unittest.main()
