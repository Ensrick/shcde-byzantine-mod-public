"""Controlled foreach boundary; these controls do not emulate Blender caches."""
import importlib.util
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import pose_mesh_fields as subject
import pose_update_channel as channel
from pose_update_channel import ApplyFailed, PoseSender, RebuildRequired


class Collection:
    def __init__(self, **fields):
        self.fields = {key: np.asarray(value).copy() for key, value in fields.items()}
        self.writes = []

    def __len__(self):
        return len(next(iter(self.fields.values())))

    def foreach_get(self, key, array):
        array[:] = self.fields[key].reshape(-1)

    def foreach_set(self, key, array):
        self.writes.append(key)
        self.fields[key][:] = np.asarray(array).reshape(self.fields[key].shape)


class Layers(list):
    active_index = 0
    active_color_name = "Color"
    default_color_name = "Color"
    active_color_index = 0
    render_color_index = 0


class Attributes(dict):
    def __iter__(self):
        return iter(self.values())


def attribute(name, domain, kind, **fields):
    return NS(name=name, domain=domain, data_type=kind, data=Collection(**fields))


class Mesh:
    """A foreach protocol fixture, never a native Mesh or normals model."""
    def __init__(self, p=10):
        self.p, self.materials = p, []
        self.name, self.session_uid = "Mesh_"+str(p), p
        self.users, self.library = 0, None
        self.use_fake_user = self.use_extra_user = False
        self.vertices = Collection(co=np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]], np.float32))
        self.edges = Collection(vertices=np.array([[0, 1], [1, 2], [2, 0]], np.int32))
        self.loops = Collection(vertex_index=np.array([0, 1, 2], np.int32), edge_index=np.array([0, 1, 2], np.int32))
        self.polygons = Collection(loop_start=np.array([0], np.int32), loop_total=np.array([3], np.int32),
            material_index=np.array([0], np.int32), use_smooth=np.array([True], np.bool_))
        self.corner_normals = Collection(vector=np.array([[0., 0., 1.]]*3, np.float32))
        self.loop_triangles = Collection(vertices=np.array([[0, 1, 2]], np.int32), loops=np.array([[0, 1, 2]], np.int32))
        attrs = [attribute("position", "POINT", "FLOAT_VECTOR", vector=self.vertices.fields["co"]),
            attribute(".edge_verts", "EDGE", "INT32_2D", value=self.edges.fields["vertices"]),
            attribute(".corner_vert", "CORNER", "INT", value=self.loops.fields["vertex_index"]),
            attribute(".corner_edge", "CORNER", "INT", value=self.loops.fields["edge_index"]),
            attribute("custom_normal", "CORNER", "INT16_2D", value=np.zeros((3, 2), np.int32)),
            attribute("UVMap", "CORNER", "FLOAT2", vector=np.zeros((3, 2), np.float32)),
            attribute("CAT_Native_Coord_123456789", "POINT", "FLOAT_VECTOR", vector=np.zeros((3, 3), np.float32)),
            attribute("Color", "CORNER", "BYTE_COLOR", color_srgb=np.ones((3, 4), np.float32),
                color=np.ones((3, 4), np.float32))]
        self.attributes = Attributes((a.name, a) for a in attrs)
        self.uv_layers = Layers([NS(name="UVMap", active_render=True, active_clone=True)])
        self.color_attributes = Layers([self.attributes["Color"]])
        self.normals_domain, self.has_custom_normals = "CORNER", True
        self.use_auto_texspace = True
        self.texspace_location, self.texspace_size = (0., 0., 0.), (1., 1., 1.)
        self.updates = self.triangulations = 0

    def as_pointer(self): return self.p
    def calc_loop_triangles(self): self.triangulations += 1

    def update(self):
        self.updates += 1
        # Alias-only fixture bookkeeping. Native rounding/custom normal/cache
        # behavior is deliberately not simulated or certified by this test.
        self.attributes["position"].data.fields["vector"][:] = self.vertices.fields["co"]


class MeshEndpointTests(unittest.TestCase):
    def endpoint(self, mesh=None, *, writable=False, validate=None):
        mesh = mesh or Mesh()
        check = validate or (lambda mapping: True)
        return mesh, subject.MeshFieldEndpoint({"logical_cohort_A": mesh}, validate=check,
            roots="a"*64, writable=writable)

    def bpy(self, mesh, objects=()):
        class IDs(list):
            def get(self, name): return next((v for v in self if v.name == name), None)
        return NS(data=NS(meshes=IDs([mesh]), objects=IDs(objects)))

    def restore_fixture(self, endpoint, frame):
        # Fixture setup only; it does not exercise or replace native setters.
        for name, data in frame.values.items():
            row = endpoint.bindings[name]
            if row.spec.role != "mutable": continue
            value = np.frombuffer(data, dtype=row.spec.dtype).reshape(row.spec.shape)
            collection = endpoint._collection(row)
            if row.collection == "mesh": setattr(collection, row.property, tuple(value[0]))
            else: collection.fields[row.property][:] = value
        for mesh in endpoint.meshes.values(): mesh.update()

    def test_exact_native_field_inventory_covers_types_bindings_and_opaque_coordinates(self):
        mesh, endpoint = self.endpoint()
        frame = endpoint.frame()
        by = frame.by_name
        prefix = "mesh/logical_cohort_A/"
        self.assertIn(prefix+"loops.edge_index", by)
        self.assertIn(prefix+"attribute/CAT_Native_Coord_123456789/vector", by)
        normal = by[prefix+"attribute/custom_normal/value"]
        self.assertEqual((normal.dtype, normal.shape, normal.domain, normal.native_type, normal.role),
            ("<i4", (3, 2), "CORNER", "INT16_2D", "mutable"))
        self.assertEqual(by[prefix+"attribute/Color/color_srgb"].role, "mutable")
        self.assertEqual(by[prefix+"attribute/Color/color"].role, "derived")
        self.assertEqual(by[prefix+"corner_normals.vector"].role, "derived")
        self.assertEqual(by[prefix+"attribute/.edge_verts/value"].role, "topology")
        self.assertEqual(frame.values[prefix+"vertices.co"], mesh.vertices.fields["co"].tobytes())
        self.assertEqual(endpoint.frame_peak_bound,
            sum(s.bytes for s in endpoint.specs)+endpoint.read_workspace_bytes+2**20)

    def test_source_endpoint_never_writes_and_ownership_refuses_before_cache_reads(self):
        mesh, endpoint = self.endpoint()
        name = next(s.name for s in endpoint.specs if s.role == "mutable")
        with self.assertRaisesRegex(ValueError, "mutable fields"):
            endpoint.write(name, endpoint.read(name))
        denied = Mesh()
        with self.assertRaisesRegex(ValueError, "unqualified"):
            self.endpoint(denied, writable=True, validate=lambda mapping: False)
        self.assertEqual(denied.triangulations, 0)
        self.assertEqual(mesh.vertices.writes, [])

    def test_complete_foreach_transaction_uses_derived_expectations_and_no_normal_setter(self):
        mesh, endpoint = self.endpoint(writable=True)
        first = endpoint.frame()
        mesh.vertices.fields["co"][0, 0] = np.float32(.25)
        mesh.attributes["UVMap"].data.fields["vector"][0, 0] = np.float32(.5)
        mesh.attributes["custom_normal"].data.fields["value"][0] = [17, -19]
        mesh.attributes["CAT_Native_Coord_123456789"].data.fields["vector"][0] = [.1, .2, .3]
        mesh.update()
        second = endpoint.frame()
        # Return fixture to exact first state without involving the receiver.
        self.restore_fixture(endpoint, first)
        receiver = endpoint.receiver(first)
        sender = PoseSender(first)
        delta = sender.prepare(second, "walk/97")
        ack = endpoint.apply(receiver, delta, bpy=self.bpy(mesh))
        sender.acknowledge(ack["sequence"], ack["observed_digest"])
        self.assertEqual(endpoint.frame().digest, second.digest)
        self.assertEqual(mesh.corner_normals.writes, [])
        self.assertEqual(mesh.loop_triangles.writes, [])
        self.assertLess(receiver.limit, subject.MAX_TRANSACTION_BYTES)
        self.assertGreater(endpoint.profile["local_guards"], endpoint.profile["full_guards"])

    def test_same_sized_domain_type_binding_and_topology_changes_require_rebuild(self):
        for change in ("domain", "kind", "uv", "color", "active_color_name", "default_color_name", "normal", "auto"):
            mesh, endpoint = self.endpoint()
            if change == "domain": mesh.attributes["UVMap"].domain = "POINT"
            elif change == "kind": mesh.attributes["custom_normal"].data_type = "INT32_2D"
            elif change == "uv": mesh.uv_layers[0].active_render = False
            elif change == "color": mesh.color_attributes.render_color_index = 1
            elif change in ("active_color_name", "default_color_name"): setattr(mesh.color_attributes, change, "Other")
            elif change == "normal": mesh.normals_domain = "POINT"
            else: mesh.use_auto_texspace = False
            with self.subTest(change=change), self.assertRaises(RebuildRequired): endpoint.guard()
        mesh, endpoint = self.endpoint()
        first = endpoint.frame()
        mesh.edges.fields["vertices"][0] = [1, 0]
        mesh.attributes[".edge_verts"].data.fields["value"][0] = [1, 0]
        with self.assertRaises(RebuildRequired): PoseSender(first).prepare(endpoint.frame(), "next")

    def test_unknown_attribute_duplicate_mesh_and_changed_material_identity_refuse(self):
        mesh = Mesh()
        mesh.attributes["text"] = attribute("text", "POINT", "STRING", value=np.array([0, 0, 0]))
        with self.assertRaisesRegex(RebuildRequired, "Unsupported"):
            self.endpoint(mesh)
        with self.assertRaisesRegex(ValueError, "distinct"):
            subject.MeshFieldEndpoint({"A": mesh, "B": mesh}, validate=lambda mapping: True, roots="a"*64)
        mesh, endpoint = self.endpoint()
        mesh.materials.append(Mesh(p=99))
        with self.assertRaisesRegex(ValueError, "material pointer"):
            endpoint.guard()

    def test_foreign_ownership_loss_after_source_read_cannot_publish_a_frame(self):
        owned = True
        mesh, endpoint = self.endpoint(validate=lambda mapping: owned)
        read = endpoint.read_validated
        last = endpoint.specs[-1].name
        def lose(name, observation):
            nonlocal owned
            result = read(name, observation)
            if name == last: owned = False
            return result
        endpoint.read_validated = lose
        with self.assertRaisesRegex(ValueError, "unqualified"):
            endpoint.frame()
        self.assertEqual(mesh.vertices.writes, [])

    def test_no_derived_or_topology_write_even_on_writable_endpoint(self):
        mesh, endpoint = self.endpoint(writable=True)
        for spec in endpoint.specs:
            if spec.role != "mutable":
                with self.subTest(field=spec.name), self.assertRaises(ValueError):
                    endpoint.write(spec.name, endpoint.read(spec.name))

    def test_normals_remain_exact_readback_expectations_and_mismatch_rolls_back(self):
        mesh, endpoint = self.endpoint(writable=True)
        first = endpoint.frame()
        mesh.vertices.fields["co"][0, 0] = .25
        mesh.update()
        mesh.corner_normals.fields["vector"][0] = [1., 0., 0.]
        second = endpoint.frame()
        mesh.vertices.fields["co"][0, 0] = 0.
        mesh.update()
        mesh.corner_normals.fields["vector"][0] = [0., 0., 1.]
        receiver = endpoint.receiver(first)
        with self.assertRaises(ApplyFailed):
            endpoint.apply(receiver, PoseSender(first).prepare(second, "next"), bpy=self.bpy(mesh))
        self.assertEqual(endpoint.frame().digest, first.digest)
        self.assertEqual(mesh.corner_normals.writes, [])

    def test_read_workspace_is_subtracted_from_transaction_admission(self):
        mesh, endpoint = self.endpoint(writable=True)
        first = endpoint.frame()
        for limit in (True, 0, endpoint.read_workspace_bytes, subject.MAX_TRANSACTION_BYTES+1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                endpoint.receiver(first, maximum_bytes=limit)
        receiver = endpoint.receiver(first, maximum_bytes=2**20)
        self.assertEqual(receiver.limit+endpoint.read_workspace_bytes, 2**20)

    def test_native_lease_refuses_foreign_user_before_any_field_write(self):
        for change in ("users", "fake", "extra", "library", "uid", "main"):
            mesh, endpoint = self.endpoint(writable=True)
            first = endpoint.frame()
            receiver = endpoint.receiver(first)
            mesh.vertices.fields["co"][0, 0] = .25; mesh.update()
            second = endpoint.frame()
            self.restore_fixture(endpoint, first)
            native = self.bpy(mesh)
            original_guard = endpoint._local_guard
            def refuse():
                if change == "users": mesh.users = 1
                elif change == "fake": mesh.use_fake_user = True
                elif change == "extra": mesh.use_extra_user = True
                elif change == "library": mesh.library = object()
                elif change == "uid": mesh.session_uid += 1
                else: native.data.meshes.clear()
                return original_guard()
            endpoint._local_guard = refuse
            with self.subTest(change=change), self.assertRaises(BaseException):
                endpoint.apply(receiver, PoseSender(first).prepare(second, "next"), bpy=native)
            self.assertEqual(mesh.vertices.writes, [])
            self.assertTrue(receiver.poisoned)
            self.assertIsNone(endpoint._lease)

    def test_full_source_bookend_runs_before_ack_even_inside_cheap_lease(self):
        roots_ok = True
        mesh, endpoint = self.endpoint(writable=True, validate=lambda mapping: roots_ok)
        first = endpoint.frame()
        receiver = endpoint.receiver(first)
        sender = PoseSender(first)
        read, reads = endpoint.read_validated, 0
        def late_change(name, observation):
            nonlocal reads, roots_ok
            value = read(name, observation); reads += 1
            if reads == 2*len(endpoint.specs): roots_ok = False
            return value
        endpoint.read_validated = late_change
        with self.assertRaises(BaseException):
            endpoint.apply(receiver, sender.prepare(first, "same"), bpy=self.bpy(mesh))
        self.assertTrue(receiver.poisoned)
        self.assertEqual(receiver.sequence, 0)
        self.assertIsNotNone(sender.pending)
        self.assertIsNone(endpoint._lease)

    def test_failed_full_root_proof_stops_nonzero_delta_rollback_writes(self):
        roots_ok = True
        mesh, endpoint = self.endpoint(writable=True, validate=lambda mapping: roots_ok)
        first = endpoint.frame()
        mesh.vertices.fields["co"][0, 0] = .25; mesh.update()
        second = endpoint.frame()
        self.restore_fixture(endpoint, first)
        receiver = endpoint.receiver(first)
        sender = PoseSender(first)
        read, observations = endpoint.read_validated, 0
        def lose_after_candidate(name, observation):
            nonlocal roots_ok, observations
            value = read(name, observation)
            if name == endpoint.specs[-1].name and endpoint._full_observation:
                observations += 1
                if observations == 2: roots_ok = False
            return value
        endpoint.read_validated = lose_after_candidate
        with self.assertRaises(BaseException):
            endpoint.apply(receiver, sender.prepare(second, "next"), bpy=self.bpy(mesh))
        self.assertEqual(mesh.vertices.writes, ["co"])
        self.assertEqual(mesh.vertices.fields["co"][0, 0], .25)
        self.assertTrue(receiver.poisoned)
        self.assertEqual(receiver.sequence, 0)
        self.assertIsNotNone(sender.pending)
        self.assertIsNone(endpoint._lease)

    def test_writes_and_flush_cannot_escape_a_native_lease(self):
        mesh, endpoint = self.endpoint(writable=True)
        spec = next(s for s in endpoint.specs if s.role == "mutable")
        with self.assertRaisesRegex(ValueError, "native lease"):
            endpoint.write(spec.name, endpoint.read(spec.name))
        with self.assertRaisesRegex(ValueError, "synchronous write lease"):
            endpoint.flush((spec.name,))

    def test_native_lease_requires_actual_typed_receiver_and_delta_before_admission(self):
        mesh, endpoint = self.endpoint(writable=True)
        first = endpoint.frame()
        receiver = endpoint.receiver(first)
        delta = PoseSender(first).prepare(first, "same")
        fake = NS(target=endpoint, sequence=0, apply=lambda value: self.fail("Forged receiver executed"))
        for actual_receiver, actual_delta in ((fake, delta), (receiver, object())):
            with self.assertRaisesRegex(ValueError, "nonreentrant"):
                endpoint.apply(actual_receiver, actual_delta, bpy=self.bpy(mesh))
            self.assertIsNone(endpoint._lease)

    def test_frame_receipts_remove_only_duplicate_validation_not_reads_or_guards(self):
        mesh, endpoint = self.endpoint()
        fields = len(endpoint.specs)
        before = dict(endpoint.profile)
        with patch.object(subject, "check_bytes", wraps=subject.check_bytes) as adapter_check, \
                patch.object(channel, "check_bytes", wraps=channel.check_bytes) as channel_check:
            endpoint.guard()
            values = {spec.name: endpoint.read(spec.name) for spec in endpoint.specs}
            endpoint.guard()
            legacy = channel.PoseFrame(endpoint.specs, values, endpoint.frame_roots)
        self.assertEqual(adapter_check.call_count+channel_check.call_count, 2*fields)
        legacy_profile = {key:endpoint.profile[key]-before[key] for key in before}
        before = dict(endpoint.profile)
        with patch.object(subject, "check_bytes", wraps=subject.check_bytes) as adapter_check, \
                patch.object(channel, "check_bytes", wraps=channel.check_bytes) as channel_check:
            actual = endpoint.frame()
        self.assertEqual(adapter_check.call_count+channel_check.call_count, fields)
        receipt_profile = {key:endpoint.profile[key]-before[key] for key in before}
        self.assertEqual(actual.digest, legacy.digest)
        self.assertEqual(actual.seals, legacy.seals)
        self.assertEqual(legacy_profile["native_reads"], receipt_profile["native_reads"])
        self.assertEqual(legacy_profile["full_guards"], receipt_profile["full_guards"])

    def test_raw_adapter_still_validates_every_read_and_typed_observation_validates_once(self):
        mesh, endpoint = self.endpoint(writable=True)
        first = endpoint.frame()
        class RawAdapter:
            guard, read = endpoint.guard, endpoint.read
        for target, expected in ((RawAdapter(), 2*len(first.specs)), (endpoint, len(first.specs))):
            before = endpoint.profile["native_reads"]
            with patch.object(subject, "check_bytes", wraps=subject.check_bytes) as adapter_check, \
                    patch.object(channel, "check_bytes", wraps=channel.check_bytes) as channel_check:
                receiver = channel.PoseReceiver(first, target)
            self.assertEqual(adapter_check.call_count+channel_check.call_count, expected)
            self.assertEqual(endpoint.profile["native_reads"]-before, len(first.specs))
            self.assertEqual(receiver.current, first.digest)

    def test_successful_lease_keeps_every_read_guard_write_and_flush(self):
        mesh, endpoint = self.endpoint(writable=True)
        first = endpoint.frame()
        mesh.vertices.fields["co"][0, 0] = .25; mesh.update()
        desired = endpoint.frame()
        self.restore_fixture(endpoint, first)
        receiver = endpoint.receiver(first)
        delta = PoseSender(first).prepare(desired, "next")
        mutable = sum(receiver.by_name[name].role == "mutable" for name, data in delta.changes)
        meshes = len({endpoint.bindings[name].mesh_key for name, data in delta.changes
            if receiver.by_name[name].role == "mutable"})
        fields = len(first.specs)
        before = dict(endpoint.profile)
        with patch.object(subject, "check_bytes", wraps=subject.check_bytes) as adapter_check, \
                patch.object(channel, "check_bytes", wraps=channel.check_bytes) as channel_check:
            ack = endpoint.apply(receiver, delta, bpy=self.bpy(mesh))
        observed = {key:endpoint.profile[key]-before[key] for key in before}
        self.assertEqual(adapter_check.call_count+channel_check.call_count, 2*fields+2*mutable+len(delta.changes))
        self.assertEqual(observed["native_reads"], 2*fields+mutable)
        self.assertEqual(observed["receipt_reads"], 2*fields+mutable)
        self.assertEqual(observed["native_writes"], mutable)
        self.assertEqual(observed["mesh_flushes"], meshes)
        self.assertEqual(observed["full_guards"], 4)
        self.assertEqual(observed["local_guards"], 11+2*mutable+meshes)
        self.assertEqual(ack["observed_digest"], desired.digest)


class ImportTests(unittest.TestCase):
    def test_cold_import_has_no_native_numpy_or_source_constructor(self):
        code = ("import sys; sys.path.insert(0,"+repr(str(Path(__file__).parent))+"); "
            "import pose_mesh_fields; assert 'bpy' not in sys.modules and 'numpy' not in sys.modules; "
            "assert not any(k in sys.modules for k in ('hybrid_batch','capture','catalogue_snapshot'))")
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__": unittest.main()
