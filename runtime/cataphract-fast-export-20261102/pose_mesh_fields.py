"""Actual Mesh foreach bindings for bounded exact pose transactions.

This is an endpoint, not a mesh allocator or a pose evaluator. Callers supply
explicit logical-occurrence/cohort keys and a fresh ownership/root validator.
Writable endpoints must bind separately owned derived meshes. Canonical or
borrowed meshes must be refused by the validator before any native write.

Coverage follows the maintained complete mesh numeric witness, adding loop-edge
indices and native UV/color binding metadata. Unsupported native attribute kinds
require a new segment/implementation; nothing is discarded or approximated.
Native mutation semantics still require the separate Blender API gate.
"""
from dataclasses import dataclass
import time
from types import MappingProxyType

from pose_update_channel import (FieldSpec, PoseDelta, PoseFrame, RebuildRequired,
    MAX_TRANSACTION_BYTES, PoseReceiver, VALIDATION_SCRATCH_BYTES,
    check_bytes, digest, inventory, need, valid_digest, ReadObservation, ValidatedFieldReader)


ATTRIBUTE_LAYOUTS = {
    "BOOLEAN": (("value", "|b1", 1),),
    "INT": (("value", "<i4", 1),),
    "INT32_2D": (("value", "<i4", 2),),
    "INT16_2D": (("value", "<i4", 2),),
    "FLOAT": (("value", "<f4", 1),),
    "FLOAT2": (("vector", "<f4", 2),),
    "FLOAT_VECTOR": (("vector", "<f4", 3),),
    "FLOAT_COLOR": (("color", "<f4", 4),),
    # sRGB returns the native byte values as normalized float32. The linear
    # color view is a derived expectation, never an additional lossy setter.
    "BYTE_COLOR": (("color_srgb", "<f4", 4), ("color", "<f4", 4)),
}
TOPOLOGY_ATTRIBUTES = {".edge_verts", ".corner_vert", ".corner_edge"}
DERIVED_ATTRIBUTES = {"position", "material_index", "sharp_face"}


def pointer(value):
    return value.as_pointer() if value is not None else 0


def layer_metadata(mesh):
    """Binding metadata is schema, independently of same-sized array payloads."""
    uv = tuple((layer.name, bool(layer.active_render), bool(layer.active_clone)) for layer in mesh.uv_layers)
    colors = mesh.color_attributes
    return dict(uv_layers=uv, uv_active_index=int(mesh.uv_layers.active_index),
        color_layers=tuple((a.name, a.domain, a.data_type) for a in colors),
        color_active_name=colors.active_color_name,
        color_default_name=colors.default_color_name,
        color_active_index=int(colors.active_color_index),
        color_render_index=int(colors.render_color_index),
        normals_domain=mesh.normals_domain, has_custom_normals=bool(mesh.has_custom_normals),
        use_auto_texspace=bool(mesh.use_auto_texspace))


def structural_metadata(mesh):
    """Fresh small native descriptors; never reconstruct thousands of specs."""
    return dict(bindings=layer_metadata(mesh),
        counts=tuple((key, len(getattr(mesh, key))) for key in
            ("vertices", "edges", "loops", "polygons", "corner_normals", "loop_triangles")),
        attributes=tuple(sorted((a.name, a.domain, a.data_type, len(a.data)) for a in mesh.attributes)))


@dataclass(frozen=True)
class _Binding:
    spec: FieldSpec
    mesh_key: str
    collection: str
    attribute: str | None
    property: str


def bindings_for(key, mesh):
    """Describe actual typed native properties without reading array payloads."""
    need(type(key) is str and 0 < len(key) <= 128 and "\x00" not in key,
        "Explicit bounded logical mesh cohort required")
    rows = []

    def add(suffix, collection, prop, dtype, width, domain, native_type, role, attribute=None):
        values = getattr(mesh, collection) if attribute is None else mesh.attributes[attribute].data
        count = 1 if collection == "mesh" else len(values)
        shape = (count,) if width == 1 else (count, width)
        spec = FieldSpec("mesh/"+key+"/"+suffix, dtype, shape, role, domain, native_type)
        rows.append(_Binding(spec, key, collection, attribute, prop))

    add("vertices.co", "vertices", "co", "<f4", 3, "POINT", "MESH_VERTEX_CO", "mutable")
    for suffix, collection, prop, width, domain in (
        ("edges.vertices", "edges", "vertices", 2, "EDGE"),
        ("loops.vertex_index", "loops", "vertex_index", 1, "CORNER"),
        ("loops.edge_index", "loops", "edge_index", 1, "CORNER"),
        ("polygons.loop_start", "polygons", "loop_start", 1, "FACE"),
        ("polygons.loop_total", "polygons", "loop_total", 1, "FACE")):
        add(suffix, collection, prop, "<i4", width, domain, "MESH_"+prop.upper(), "topology")
    add("polygons.material_index", "polygons", "material_index", "<i4", 1,
        "FACE", "MESH_MATERIAL_INDEX", "mutable")
    add("polygons.use_smooth", "polygons", "use_smooth", "|b1", 1,
        "FACE", "MESH_USE_SMOOTH", "mutable")
    add("corner_normals.vector", "corner_normals", "vector", "<f4", 3,
        "CORNER", "MESH_CORNER_NORMAL", "derived")
    for prop in ("vertices", "loops"):
        add("loop_triangles."+prop, "loop_triangles", prop, "<i4", 3,
            "FACE", "MESH_TRIANGLE_"+prop.upper(), "derived")
    for attr in mesh.attributes:
        if attr.data_type not in ATTRIBUTE_LAYOUTS:
            raise RebuildRequired("Unsupported complete native attribute kind: "+attr.name+"/"+attr.data_type)
        for prop, dtype, width in ATTRIBUTE_LAYOUTS[attr.data_type]:
            role = ("topology" if attr.name in TOPOLOGY_ATTRIBUTES else
                "derived" if attr.name in DERIVED_ATTRIBUTES
                or (attr.data_type == "BYTE_COLOR" and prop == "color") else "mutable")
            add("attribute/"+attr.name+"/"+prop, "attributes", prop, dtype, width,
                attr.domain, attr.data_type, role, attr.name)
    for prop in ("texspace_location", "texspace_size"):
        # These RNA vectors are generated from positions when auto texspace is
        # enabled, and explicit native properties otherwise.
        spec = FieldSpec("mesh/"+key+"/"+prop, "<f4", (1, 3),
            "derived" if mesh.use_auto_texspace else "mutable", "OBJECT", "MESH_"+prop.upper())
        rows.append(_Binding(spec, key, "mesh", None, prop))
    return tuple(rows)


class MeshFieldEndpoint(ValidatedFieldReader):
    """Read one source frame or mutate one admitted derived-mesh segment.

    validate(mapping) must freshly prove exact native IDs, exclusive permitted
    users and immutable shader/image/case roots; it must return exact True.
    Source endpoints use a read-only source validator and writable=False.
    The endpoint creates and deletes no native IDs and owns no source arrays.
    """
    def __init__(self, meshes, *, validate, roots, writable=False):
        need(type(meshes) is dict and 0 < len(meshes) <= 512 and callable(validate)
            and type(writable) is bool and valid_digest(roots), "Explicit mesh endpoint contract required")
        self.meshes = MappingProxyType(dict(meshes))
        self.validate, self.writable, self.roots = validate, writable, roots
        self._lease = None
        self._lease_invalid = False
        self._read_ordinal = 0
        self._full_observation = False
        self.profile = {key: 0 for key in ("full_guards", "local_guards", "native_writes", "mesh_flushes",
            "native_reads", "receipt_reads", "legacy_reads")}
        self.profile.update(full_guard_seconds=0., local_guard_seconds=0., native_write_seconds=0.)
        need(len({pointer(m) for m in meshes.values()}) == len(meshes)
            and all(pointer(m) > 0 for m in meshes.values()), "One explicit logical key per distinct native Mesh required")
        self.identities = {key: pointer(mesh) for key, mesh in meshes.items()}
        self.materials = {key: tuple(pointer(m) for m in mesh.materials) for key, mesh in meshes.items()}
        need(self.validate(dict(self.meshes)) is True, "Native mesh/source ownership and roots are unqualified")
        for mesh in self.meshes.values():
            mesh.calc_loop_triangles()  # Native derived-cache observation, never a fabricated topology.
        self.metadata = {key: structural_metadata(mesh) for key, mesh in self.meshes.items()}
        rows = tuple(sorted((row for key, mesh in self.meshes.items() for row in bindings_for(key, mesh)),
            key=lambda row: row.spec.name))
        self.specs = tuple(row.spec for row in rows)
        inventory(self.specs)  # Admit all counts/layout bytes before allocating payloads.
        self.bindings = MappingProxyType({row.spec.name: row for row in rows})
        # foreach_get needs a writable NumPy array before returning immutable
        # bytes. Account for that SECOND read buffer; the generic transport
        # deliberately does not assume an adapter's implementation workspace.
        self.read_workspace_bytes = max(spec.bytes for spec in self.specs)
        self.frame_peak_bound = (sum(spec.bytes for spec in self.specs)
            + self.read_workspace_bytes + VALIDATION_SCRATCH_BYTES)
        self.frame_roots = digest(["cat-native-mesh-fields/1", roots, self.metadata])
        self.guard()

    def _full_guard(self):
        began = time.monotonic()
        try:
            need(self.validate(dict(self.meshes)) is True, "Native mesh/source ownership and roots are unqualified")
            for key, mesh in self.meshes.items():
                need(pointer(mesh) == self.identities[key]
                    and tuple(pointer(m) for m in mesh.materials) == self.materials[key],
                    "Native Mesh/material pointer changed inside a pose segment")
                if structural_metadata(mesh) != self.metadata[key]:
                    raise RebuildRequired("Native field/domain/type/count/normal/UV/color schema changed: "+key)
        except BaseException:
            if self._lease is not None: self._lease_invalid = True
            raise
        self.profile["full_guards"] += 1
        self.profile["full_guard_seconds"] += time.monotonic()-began
        return True

    def _local_guard(self):
        try:
            return self._check_local()
        except BaseException:
            if self._lease is not None: self._lease_invalid = True
            raise

    def _check_local(self):
        """Fresh counted native bindings, without repeating a global graph walk.

        All originally admitted Object.data edges must remain, and the native
        counted users must equal precisely those edges. Replacing one known
        edge with a foreign edge cannot hide behind an unchanged user count.
        Full source/structural checks bracket every complete observation.
        """
        began = time.monotonic()
        need(not self._lease_invalid, "Native lease lost its full proof; rebuild before any further write")
        bpy, rows = self._lease
        for key, row in rows.items():
            mesh = self.meshes[key]
            need(bpy.data.meshes.get(row["name"]) is mesh and pointer(mesh) == row["pointer"]
                and mesh.session_uid == row["uid"] and mesh.library is None
                and not mesh.use_fake_user and not mesh.use_extra_user
                and mesh.users == len(row["objects"]), "Derived Mesh ID/library/ownership changed during numeric lease")
            need(all(bpy.data.objects.get(name) is ob and pointer(ob) == p
                and ob.session_uid == uid and ob.data is mesh
                for ob, name, p, uid in row["objects"]),
                "Known native Object.data binding changed during numeric lease")
        self.profile["local_guards"] += 1
        self.profile["local_guard_seconds"] += time.monotonic()-began
        return True

    def guard(self):
        need(not self._lease_invalid, "Native lease lost its full proof; rebuild before any further write")
        if self._lease is None:
            return self._full_guard()
        self._local_guard()
        if self._full_observation:
            self._full_guard()
            self._local_guard()
            self._full_observation = False
        return True

    def _collection(self, row):
        mesh = self.meshes[row.mesh_key]
        if row.attribute is not None:
            return mesh.attributes[row.attribute].data
        return mesh if row.collection == "mesh" else getattr(mesh, row.collection)

    def _read_native(self, name):
        import numpy as np
        row = self.bindings[name]
        values = np.empty(row.spec.shape, dtype=row.spec.dtype)
        collection = self._collection(row)
        if row.collection == "mesh": values[0] = tuple(getattr(collection, row.property))
        else: collection.foreach_get(row.property, values.reshape(-1))
        data = values.tobytes(order="C")
        self.profile["native_reads"] += 1
        return data

    def _observed_read(self, name):
        # The generic receiver calls guard immediately after its full ordered
        # observation. That call must perform the expensive source/structural
        # bookend BEFORE an ACK, including rollback and initialization reads.
        if name == self.specs[self._read_ordinal].name:
            self._read_ordinal += 1
            if self._read_ordinal == len(self.specs):
                self._full_observation = True
                self._read_ordinal = 0
        else:
            self._read_ordinal = 1 if name == self.specs[0].name else 0
    def read(self, name):
        """Preserve the legacy exact immutable, fully validated bytes contract."""
        data = self._read_native(name)
        check_bytes(self.bindings[name].spec, data)
        self._observed_read(name)
        self.profile["legacy_reads"] += 1
        return data

    def read_validated(self, name, observation):
        need(type(observation) is ReadObservation, "Current consumer-owned read observation required")
        data = self._read_native(name)  # Fresh native foreach read on EVERY call, never a cached receipt/payload.
        receipt = observation.validated(self.bindings[name].spec, data)
        self._observed_read(name)
        self.profile["receipt_reads"] += 1
        return receipt

    def frame(self):
        self.guard()
        result = PoseFrame.from_reader(self.specs, self, self.frame_roots)
        self.guard()
        return result

    def receiver(self, first, *, maximum_bytes=MAX_TRANSACTION_BYTES):
        """Include actual foreach read workspace in the total transaction cap."""
        need(self.writable and type(maximum_bytes) is int
            and 0 < maximum_bytes <= MAX_TRANSACTION_BYTES
            and maximum_bytes > self.read_workspace_bytes,
            "Owned native receiver requires admitted adapter read workspace")
        return PoseReceiver(first, self,
            transaction_bytes=maximum_bytes-self.read_workspace_bytes)

    def apply(self, receiver, delta, *, bpy):
        """Admit one synchronous numeric lease; expose ACK only after closure.

        The lease contains foreach writes and Mesh.update/cache observations
        only. It never changes frames, runs operators or dispatches handlers.
        Complete source/ownership/schema checks precede and follow the lease;
        fresh native identity/user/binding checks still precede each write.
        """
        need(self.writable and self._lease is None and not self._lease_invalid
            and type(receiver) is PoseReceiver and type(delta) is PoseDelta and receiver.target is self,
            "One nonreentrant owned native numeric lease required")
        self._full_guard()
        objects = {pointer(mesh): [] for mesh in self.meshes.values()}
        for ob in bpy.data.objects:
            p = pointer(getattr(ob, "data", None))
            if p in objects: objects[p].append((ob, ob.name, pointer(ob), ob.session_uid))
        rows = {key: dict(name=mesh.name, pointer=pointer(mesh), uid=mesh.session_uid,
            objects=tuple(objects[pointer(mesh)])) for key, mesh in self.meshes.items()}
        self._lease = (bpy, rows)
        self._read_ordinal, self._full_observation = 0, False
        previous = receiver.sequence
        primary = None
        try:
            self._local_guard()
            acknowledgement = receiver.apply(delta)
        except BaseException as error:
            primary = error
            raise
        finally:
            try:
                self._local_guard()
                self._full_guard()
            except BaseException as cleanup:
                receiver.poisoned = True
                if primary is not None:
                    raise BaseExceptionGroup("Native pose lease and final proof failed", [primary, cleanup])
                raise
            finally:
                self._lease = None
                self._read_ordinal, self._full_observation = 0, False
        need(receiver.sequence == previous+1, "Native lease did not acknowledge exactly one pose")
        return acknowledgement

    def write(self, name, data):
        import numpy as np
        row = self.bindings[name]
        need(self.writable and self._lease is not None and row.spec.role == "mutable",
            "Only admitted derived Mesh mutable fields in a native lease may be written")
        check_bytes(row.spec, data)
        self.guard()
        collection = self._collection(row)
        mesh = self.meshes[row.mesh_key]
        if row.attribute is not None:
            attr = mesh.attributes[row.attribute]
            need(attr.domain == row.spec.domain and attr.data_type == row.spec.native_type,
                "Native attribute domain/type changed before a field write")
        need(row.collection == "mesh" or len(collection) == row.spec.shape[0],
            "Native field extent changed before a field write")
        values = np.frombuffer(data, dtype=row.spec.dtype).reshape(row.spec.shape)
        began = time.monotonic()
        if row.collection == "mesh": setattr(collection, row.property, tuple(values[0]))
        else: collection.foreach_set(row.property, values.reshape(-1))
        self.profile["native_writes"] += 1
        self.profile["native_write_seconds"] += time.monotonic()-began

    def flush(self, names):
        need(type(names) is tuple and all(name in self.bindings for name in names), "Exact changed-field inventory required")
        need(self.writable and self._lease is not None, "Native cache flush requires the admitted synchronous write lease")
        self.guard()
        changed = {self.bindings[name].mesh_key for name in names if self.bindings[name].spec.role == "mutable"}
        for key in sorted(changed):
            self.guard()
            mesh = self.meshes[key]
            mesh.update()
            mesh.calc_loop_triangles()
            self.profile["mesh_flushes"] += 1
        self.guard()
