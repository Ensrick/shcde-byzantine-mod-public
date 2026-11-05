"""Finite CPU field/cohort qualification over the maintained source capture.

No rendering, rig construction, frame evaluation, source writes or archives live
here. The caller owns the existing full capture and its source lifetime. Every
new Mesh is explicitly registered with that pool and retired before pool close.
"""
from dataclasses import dataclass
import hashlib
import time
from types import MappingProxyType

from pose_update_channel import PoseDelta, PoseSender, RebuildRequired, digest
from pose_mesh_fields import MeshFieldEndpoint
from bounded_mesh_cleanup import MeshIdentity, local_guard, retire_owned

MAX_AUX_BYTES = 96*2**20
MAX_COHORTS = 256
COORDINATE_PREFIX = "CAT_Native_Coord_"


def need(value, message):
    if not value: raise RuntimeError(message)


def pointer(value):
    return value.as_pointer() if value is not None else 0


@dataclass(frozen=True)
class Cohort:
    key: str
    source: str
    coordinate_source: str
    materials: tuple
    material_names: tuple
    material_ids: tuple
    coordinates: tuple
    cases: tuple


class CohortPlan:
    """Stable logical identity replaces only the ephemeral prototype Mesh ID."""
    def __init__(self, capture, cases):
        need(type(cases) is tuple and len(set(cases)) == len(cases) and cases,
            "Explicit unique color cases required")
        rows, covered, material_names = {}, set(), {}
        for case in cases:
            need(case in capture.base_cases, "Unknown original source case")
            pieces = tuple(capture.render_catalog.pieces(case, case+"__face_0"))
            need(len({p.key for p in pieces}) == len(pieces), "Repeated original logical piece")
            for piece in pieces:
                name = piece.key
                need(name in capture.clones and piece.prototype is capture.clones[name]
                    and piece.coordinate_source == name and piece.facing_anchor == name,
                    "Source field fan-out requires exact unjoined logical prototypes")
                need(len(piece.materials) == len(piece.prototype.data.materials),
                    "Original cohort slot extent differs")
                names = tuple(m.name if m is not None else None for m in piece.materials)
                for material in piece.materials:
                    if material is not None:
                        p = pointer(material)
                        need(p > 0 and material_names.get(material.name, p) == p,
                            "Native material names cannot alias distinct IDs")
                        material_names[material.name] = p
                coordinates = set()
                for material in piece.materials:
                    for node in material.node_tree.nodes if material is not None and material.node_tree else ():
                        if node.type == "ATTRIBUTE" and node.attribute_name.startswith(COORDINATE_PREFIX):
                            need(node.attribute_type == "GEOMETRY", "Exact baked coordinate attribute type required")
                            if node.outputs["Vector"].is_linked: coordinates.add(node.attribute_name)
                key = digest([name, names, piece.coordinate_source])
                identity = (name, piece.coordinate_source,
                    tuple((pointer(m), m.session_uid) if m is not None else (0, 0) for m in piece.materials),
                    names, tuple(sorted(coordinates)))
                if key in rows:
                    need(rows[key][0] == identity, "Logical material/coordinate cohort collision")
                    rows[key][2].append(case)
                else:
                    rows[key] = (identity, tuple(piece.materials), [case])
                covered.add(name)
        need(0 < len(rows) <= MAX_COHORTS, "Bounded explicit cohort union required")
        cohorts = []
        for key, (identity, materials, memberships) in sorted(rows.items()):
            name, coordinate_source, material_ids, names, coordinates = identity
            cohorts.append(Cohort(key, name, coordinate_source, materials, names, material_ids, coordinates, tuple(memberships)))
        self.cohorts = tuple(cohorts)
        self.sources = tuple(sorted(capture.clones))
        self.covered = tuple(sorted(covered))
        self.source_only = tuple(sorted(set(self.sources)-covered))
        self.cases = cases
        self.by_key = MappingProxyType({row.key: row for row in self.cohorts})
        self.digest = digest(self.semantic_record())

    def semantic_record(self):
        return dict(sources=self.sources, cases=self.cases, source_only=self.source_only,
            cohorts=[dict(key=c.key, source=c.source, coordinate_source=c.coordinate_source,
                materials=c.material_names, coordinates=c.coordinates, cases=c.cases) for c in self.cohorts])

    def validate_current(self, capture):
        actual = CohortPlan(capture, self.cases)
        need(actual.digest == self.digest, "Source/material/coordinate cohort schema changed; explicit rebuild required")
        need(all(row.material_ids == actual.by_key[row.key].material_ids
            for row in self.cohorts), "Native material cohort roots changed across the source pose")
        return dict(complete=True, source_count=len(self.sources), cohort_count=len(self.cohorts),
            color_source_count=len(self.covered), source_only_count=len(self.source_only), plan_sha256=self.digest)


def cohort_material_roots(capture, plan):
    """Complete maintained shader/image roots, without decoding pixel buffers."""
    import frozen_pose as native
    materials = {pointer(m): m for row in plan.cohorts for m in row.materials if m is not None}
    aliases = {p: m.name for p, m in materials.items()}
    for key, pair in capture.coordinates.items():
        for ob in pair: aliases[pointer(ob)] = "coordinate_"+str(key)
    images = {}
    for material in materials.values():
        for node in material.node_tree.nodes:
            image = getattr(node, "image", None)
            if image is not None:
                aliases[pointer(image)] = image.name
                images[pointer(image)] = image
    need(len(materials) <= 1024 and len(images) <= 256, "Bounded exact cohort shader/image roots required")
    record = dict(materials={m.name: dict(pointer=p, uid=m.session_uid,
        settings=native.scalars(m), cycles=native.scalars(m.cycles), custom=native._custom(m),
        tree=native._tree(m.node_tree, aliases)) for p, m in materials.items()},
        images={image.name: native.image_state(image) for image in images.values()})
    return dict(sha256=digest(record), materials=len(materials), images=len(images))


def auxiliary_receipt(capture, np):
    """Read exact pre-facing CPU arrays/frames separately from the v1 payload."""
    from full_catalogue_probe import frame_scalar_fields
    scalar = frame_scalar_fields(capture)
    total, arrays = 0, {}
    for name in sorted(capture.clones):
        row = {}
        for key, source, dtype in (("points", capture.points[name], np.dtype("<f8")),
                ("triangles", capture.triangles[name], np.dtype("<i4"))):
            need(type(source) is np.ndarray and source.dtype == dtype and source.ndim == 2
                and source.shape[1] == 3, "Exact original CPU auxiliary field required")
            total += source.nbytes
            need(total <= MAX_AUX_BYTES, "Original CPU auxiliary fields exceed96MiB")
            need(source.flags.c_contiguous, "Original CPU auxiliary layout must remain contiguous")
            flat, step = source.reshape(-1), max(1, 2**20//source.dtype.itemsize)
            need(all(np.isfinite(flat[offset:offset+step]).all() for offset in range(0, flat.size, step)),
                "Nonfinite original CPU auxiliary field")
            row[key] = dict(dtype=source.dtype.str, shape=list(source.shape), bytes=source.nbytes,
                sha256=hashlib.sha256(source).hexdigest())
        arrays[name] = row
    record = dict(scalar_sha256=digest(scalar), arrays=arrays, numeric_bytes=total)
    return dict(**record, sha256=digest(record))


class FanoutArena:
    """Diagnostic-owned source replicas/cohorts; no objects or live pool slots.

    The full capture owns evaluation and source cleanup. An explicit borrower
    close gate must stay installed until this arena has retired every Mesh.
    """
    def __init__(self, capture, bpy, np, plan, source_roots):
        self.cap, self.bpy, self.np, self.plan, self.roots = capture, bpy, np, plan, source_roots
        self.owned, self.references, self.cohorts, self.clients = {}, {}, {}, {}
        self.unregistered, self.identities = {}, {}
        self.reference_endpoint = self.reference_sender = self.reference_receiver = None
        self.closed = self.closing = False
        self.cleanup_receipt = None
        self.cleanup_checkpoint = self.cleanup_deadline = None
        self.owner = self  # Named close-lease protocol; no unrelated native owner.
        self.timings = dict(native_copy_seconds=0., reference_update_seconds=0.,
            cohort_update_seconds=0., qa_copy_seconds=0., qa_witness_seconds=0., cleanup_seconds=0.)

    def own_copy(self, mesh):
        need(not self.closed and not self.closing, "Closed/closing fan-out arena")
        before = {pointer(value) for value in self.bpy.data.meshes}
        began = time.perf_counter(); copied = mesh.copy()
        self.timings["native_copy_seconds"] += time.perf_counter()-began
        p = pointer(copied)
        need(p > 0 and p not in before and p not in self.owned,
            "Native copy must return a new independent Mesh")
        self.owned[p] = copied  # Own the verified allocation before pool registration can fail.
        self.identities[p] = MeshIdentity.capture(copied)
        self.unregistered[p] = (copied, copied.session_uid)
        need(copied.users == 0 and copied.library is None and not copied.use_fake_user and not copied.use_extra_user,
            "New native copy must be unused/local with no fake/extra user")
        self.cap._own("meshes", copied)
        self.unregistered.pop(p)
        return copied

    def guard(self, meshes):
        need(not self.closed and not self.closing and type(meshes) is dict and meshes,
            "Explicit current owned fan-out Mesh subset required")
        for mesh in meshes.values():
            p = pointer(mesh)
            need(p in self.identities, "Missing allocation-time fan-out Mesh identity")
            local_guard(mesh, self.identities[p], self.bpy, self.cap, self.owned, self.unregistered)
        need(len({pointer(m) for m in meshes.values()}) == len(meshes)
            and all(self.owned.get(pointer(m)) is m
                and (self.cap._owned["meshes"].get(pointer(m)) is m or (
                    pointer(m) not in self.cap._owned["meshes"]
                    and self.unregistered.get(pointer(m)) == (m, m.session_uid)))
                and self.bpy.data.meshes.get(m.name) is m and m.library is None
                and not m.use_fake_user and not m.use_extra_user and m.users == 0 for m in meshes.values()),
            "Fan-out mesh identity/library/users changed")
        registered = [m for m in meshes.values() if pointer(m) not in self.unregistered]
        if registered: self.cap._preflight_meshes(registered, allow_slots=False)
        return True

    def source_guard(self, meshes):
        need(set(meshes) == set(self.cap.clones) and all(
            self.cap.clones[name].data is mesh and self.bpy.data.meshes.get(mesh.name) is mesh
            for name, mesh in meshes.items()), "Current source snapshot identity changed")
        return True

    def prepare_references(self, frame):
        need(not self.references and self.reference_endpoint is None, "Cold source replicas prepare once")
        for name in self.plan.sources: self.references[name] = self.own_copy(self.cap.clones[name].data)
        self.reference_endpoint = MeshFieldEndpoint(self.references, validate=self.guard, roots=self.roots, writable=True)
        need(self.reference_endpoint.frame().digest == frame.digest, "Native source reference copies changed exact fields")
        self.reference_sender = PoseSender(frame)
        self.reference_receiver = self.reference_endpoint.receiver(frame)

    def reader(self):
        return MeshFieldEndpoint({name: self.cap.clones[name].data for name in self.plan.sources},
            validate=self.source_guard, roots=self.roots)

    def update_references(self, frame, phase):
        delta = self.reference_sender.prepare(frame, "lance_walk/"+str(phase))
        began = time.perf_counter()
        ack = self.reference_endpoint.apply(self.reference_receiver, delta, bpy=self.bpy)
        self.timings["reference_update_seconds"] += time.perf_counter()-began
        # ACK is intentionally withheld from the sender until every cohort and
        # source bookend qualifies. A partial gate failure terminates the arena.
        return delta, ack

    def bind_cohort(self, mesh, cohort):
        need(len(mesh.materials) == len(cohort.materials), "Fixed cohort material slot count changed")
        for index, material in enumerate(cohort.materials): mesh.materials[index] = material
        case = self.cap.base_cases[cohort.cases[0]]
        self.cap._coordinate_attributes(cohort.coordinate_source, mesh, case)
        actual = tuple(sorted(a.name for a in mesh.attributes if a.name.startswith(COORDINATE_PREFIX)))
        source = self.references[cohort.source]
        prior = {a.name for a in source.attributes if a.name.startswith(COORDINATE_PREFIX)}
        need(set(actual) == prior | set(cohort.coordinates), "Exact original baked coordinate inventory differs")

    def fresh_reference(self, cohort):
        began = time.perf_counter()
        mesh = self.own_copy(self.references[cohort.source])
        self.bind_cohort(mesh, cohort)
        self.timings["qa_copy_seconds"] += time.perf_counter()-began
        return mesh

    def retire(self, mesh):
        p = pointer(mesh)
        need(not self.closed and not self.closing, "Closed/closing fan-out arena")
        return retire_owned(self.bpy, self.cap, self.owned, self.unregistered, self.identities,
            selected=(p,), after_retire=self._retired)

    def _retired(self, pointer, mesh):
        # Never inspect removed native wrappers. Endpoints can hold copied RNA
        # maps, so discard those Python roots once closing has actually begun.
        if self.closing:
            self.reference_endpoint = self.reference_sender = self.reference_receiver = None
            self.clients.clear()
        for mapping in (self.references, self.cohorts):
            for key in tuple(key for key, value in mapping.items() if value is mesh):
                mapping.pop(key)

    def refresh_cohorts(self, phase):
        from frozen_pose import _mesh
        complete, changed, transported, witnesses = 0, 0, 0, []
        for cohort in self.plan.cohorts:
            fresh = None
            try:
                fresh = self.fresh_reference(cohort)
                root = digest([self.roots, self.plan.digest, cohort.key])
                expected_reader = MeshFieldEndpoint({cohort.key: fresh}, validate=self.guard, roots=root)
                expected = expected_reader.frame()
                if cohort.key not in self.cohorts:
                    mesh = self.own_copy(fresh)
                    self.cohorts[cohort.key] = mesh
                    target = MeshFieldEndpoint({cohort.key: mesh}, validate=self.guard, roots=root, writable=True)
                    need(target.frame().digest == expected.digest, "Cold cohort copy changed native fields")
                    self.clients[cohort.key] = (target, target.receiver(expected))
                else:
                    target, receiver = self.clients[cohort.key]
                    if expected.schema != receiver.schema or expected.specs != receiver.specs:
                        raise RebuildRequired("Cohort topology/schema changed; explicit rebuild required")
                    delta = PoseDelta(receiver.sequence+1, "lance_walk/"+str(phase), receiver.schema,
                        receiver.current, expected.digest, tuple((s.name, expected.values[s.name])
                            for s in expected.specs if expected.seals[s.name] != receiver.seals[s.name]))
                    began = time.perf_counter()
                    target.apply(receiver, delta, bpy=self.bpy)
                    self.timings["cohort_update_seconds"] += time.perf_counter()-began
                    changed += len(delta.changes); transported += delta.bytes
                    del delta
                began = time.perf_counter()
                current_witness, expected_witness = _mesh(self.cohorts[cohort.key], self.np), _mesh(fresh, self.np)
                need(current_witness == expected_witness,
                    "Complete maintained fresh/cohort native Mesh witness differs")
                need(tuple(pointer(m) for m in self.cohorts[cohort.key].materials)
                    == tuple(pointer(m) for m in cohort.materials), "Cohort DATA material binding changed")
                self.timings["qa_witness_seconds"] += time.perf_counter()-began
                witnesses.append((cohort.key, digest(expected_witness)))
                complete += 1
                del expected, expected_reader, current_witness, expected_witness
            finally:
                if fresh is not None: self.retire(fresh)
        need(complete == len(self.plan.cohorts), "Incomplete owned cohort refresh")
        return dict(complete=True, cohorts=complete, changed_fields=changed, transported_bytes=transported,
            exactly_one_transient_reference=True, native_fields_and_materials_exact=True,
            native_witness_sha256=digest(witnesses), witnesses=witnesses)

    def acknowledge_phase(self, delta, ack):
        need(delta is not None and ack["sequence"] == delta.sequence, "Exact pending source phase ACK required")
        self.reference_sender.acknowledge(ack["sequence"], ack["observed_digest"])

    def close(self, *, checkpoint=None, deadline=None):
        if self.closed: return dict(complete=True, already_closed=True, remaining_owned_ids=0)
        checkpoint = self.cleanup_checkpoint if checkpoint is None else checkpoint
        deadline = self.cleanup_deadline if deadline is None else deadline
        began = time.perf_counter()
        self.closing = True
        counts = dict(reference_meshes=len(self.references), cohort_meshes=len(self.cohorts))
        try:
            receipt = retire_owned(self.bpy, self.cap, self.owned, self.unregistered, self.identities,
                after_retire=self._retired, checkpoint=checkpoint, deadline=deadline)
            need(not self.owned and not self.unregistered and not self.identities,
                "Fan-out arena retained native Mesh IDs")
            self.references.clear(); self.cohorts.clear(); self.clients.clear()
            self.reference_endpoint = self.reference_sender = self.reference_receiver = None
            receipt.update(counts, python_roots_released=True)
            self.cleanup_receipt = receipt
            self.closed = True
            return receipt
        except BaseException as error:
            self.cleanup_receipt = getattr(error, "receipt", getattr(error, "cleanup_receipt", None))
            raise
        finally:
            self.timings["cleanup_seconds"] += time.perf_counter()-began
