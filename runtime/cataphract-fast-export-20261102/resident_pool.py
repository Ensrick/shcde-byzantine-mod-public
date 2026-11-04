"""Explicit opt-in residency policy around the unchanged native pool renderer.

Slot handles translate its documented hide intent into ray flags/light energy.
Actual Main ownership always contains real Blender IDs. No renderer callback,
global patch, original asset, historical helper or frozen archive is modified.
"""
from collections import Counter, namedtuple
from functools import wraps
import math
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from camera_geometry_keeper import VISIBILITY, parking_translation

MAX_MESHES, MAX_INSTANCES, MAX_OWNERS = 256, 7600, 8192
HOT_TRANSFORMS = frozenset(("rotation_mode", "location", "rotation_euler", "rotation_quaternion",
    "rotation_axis_angle", "scale", "delta_location", "delta_rotation_euler", "delta_rotation_quaternion",
    "delta_scale", "matrix_world", "pass_index"))
ReadOnlySlot = namedtuple("ReadOnlySlot", "link material")


def timed(method):
    @wraps(method)
    def measured(self, *args, **kwargs):
        start = time.monotonic()
        try:
            return method(self, *args, **kwargs)
        finally:
            row = self.timings.setdefault(method.__name__, dict(calls=0, seconds=0.))
            row["calls"] += 1
            row["seconds"] += time.monotonic()-start
    return measured


def need(value, message):
    if not value:
        raise RuntimeError(message)


def pointer(value):
    return value.as_pointer() if value is not None else 0


def changed_bool(owner, name, value):
    need(type(value) is bool and type(getattr(owner, name)) is bool, "Actual boolean ray flags required")
    if getattr(owner, name) != value:
        setattr(owner, name, value)
    need(getattr(owner, name) is value, "Native ray flag did not read back")


def fresh_collection_memberships(data, targets):
    """Exact Blender4.4 Object.users_collection order, one fresh container scan.

    bpy_types.Object.users_collection scans every Main Collection followed by
    every Scene embedded master, using BOOLEAN direct-object membership. Include
    unlinked/library/hidden containers; never recurse or substitute evaluated IDs.
    No result or container list is retained beyond this one guard invocation.
    """
    owners = {p: [] for p in targets}
    for collection in (*data.collections, *(scene.collection for scene in data.scenes)):
        seen = set()
        for ob in collection.objects[:]:
            p = pointer(ob)
            if p in owners and p not in seen:
                owners[p].append(collection)
                seen.add(p)
    return {p: tuple(values) for p, values in owners.items()}


class ResidentObjectHandle:
    """Typed legacy-slot protocol; hide_render is logical intent, never native hiding."""
    def __init__(self, native, *, desired=None):
        need(native.type == "MESH" and native.hide_render is False,
             "Unhidden actual owned Mesh object required")
        object.__setattr__(self, "native", native)
        object.__setattr__(self, "_data", pointer(native.data))
        object.__setattr__(self, "_desired", dict(desired or {n: bool(getattr(native, n)) for n in VISIBILITY}))
        need(set(self._desired) == set(VISIBILITY) and all(type(v) is bool for v in self._desired.values()),
             "Complete actual six-ray state required")
        object.__setattr__(self, "_hidden", True)
        self.hide_render = True

    def __getattr__(self, name):
        if name == "hide_render":
            return self._hidden
        if name in VISIBILITY:
            return self._desired[name]
        if name == "material_slots":
            return tuple(ReadOnlySlot(s.link, s.material) for s in self.native.material_slots)
        if name in ("constraints", "modifiers", "users_collection"):
            return tuple(getattr(self.native, name))
        if name == "light_linking":
            raise AttributeError("Light links belong to the explicit registry")
        return getattr(self.native, name)

    def __setattr__(self, name, value):
        need(self.native.hide_render is False and pointer(self.native.data) == self._data,
             "Resident native visibility/data binding changed outside its protocol")
        if name == "hide_render":
            need(type(value) is bool, "Logical hide intent must be a bool")
            object.__setattr__(self, "_hidden", value)
            for flag, desired in self._desired.items():
                changed_bool(self.native, flag, False if value else desired)
        elif name in VISIBILITY:
            need(type(value) is bool, "Desired ray flag must be a bool")
            self._desired[name] = value
            changed_bool(self.native, name, False if self._hidden else value)
        elif name == "data":
            need(pointer(value) == self._data, "Resident Object.data is immutable")
        elif name in ("parent", "light_linking", "material_slots"):
            raise RuntimeError("Resident structural relationships are immutable")
        elif name in HOT_TRANSFORMS:
            setattr(self.native, name, value)
        else:
            raise RuntimeError("Undeclared resident object setter: "+name)


class ResidentLightHandle:
    """Owned slot light stays in the graph; logical hiding writes only energy0."""
    def __init__(self, native):
        need(native.type == "LIGHT" and native.hide_render is False, "Actual unhidden owned Light required")
        energy = float(native.data.energy)
        need(math.isfinite(energy) and energy > 0, "Exact positive source light energy required")
        object.__setattr__(self, "native", native)
        object.__setattr__(self, "_data", pointer(native.data))
        object.__setattr__(self, "_energy", energy)
        object.__setattr__(self, "_hidden", False)
        self.hide_render = True

    def __getattr__(self, name):
        return self._hidden if name == "hide_render" else getattr(self.native, name)

    def __setattr__(self, name, value):
        need(self.native.hide_render is False and pointer(self.native.data) == self._data,
             "Resident Light structural state changed")
        if name == "hide_render":
            need(type(value) is bool, "Logical light hide intent must be a bool")
            energy = 0. if value else self._energy
            if float(self.native.data.energy) != energy:
                self.native.data.energy = energy
            need(float(self.native.data.energy) == energy, "Native light energy did not read back exactly")
            object.__setattr__(self, "_hidden", value)
        elif name in ("data", "parent", "light_linking"):
            raise RuntimeError("Resident Light relationships are immutable")
        elif name == "matrix_world":
            setattr(self.native, name, value)
        else:
            raise RuntimeError("Undeclared resident light setter: "+name)


class ResidentGeometryRegistry:
    """One-pose fixed bindings; pool remains the exclusive owner of native IDs."""
    def __init__(self, capture, bpy):
        self.cap, self.bpy = capture, bpy
        self.instances, self.keepers, self.entries, self.owners = {}, {}, {}, {}
        self.frozen, self.released = False, False
        self.phase = capture.phase
        self.mesh_bindings = {}
        self.mesh_materials = {}
        self.keeper_matrices = {}
        self.keeper_bounds = {}
        self.timings, self.light_bindings = {}, {}

    @staticmethod
    def mesh_key(piece):
        # Coordinate-source recipes may differ even when Mesh and material IDs match.
        return (pointer(piece.prototype.data), tuple(pointer(m) for m in piece.materials), piece.coordinate_source)

    def own_object(self, ob, kind, **metadata):
        self.cap._own("objects", ob)
        p = pointer(ob)
        need(p not in self.owners and len(self.owners) < MAX_OWNERS, "Bounded unique explicit registry owner required")
        self.owners[p] = dict(kind=kind, **metadata)
        return ob

    @timed
    def prepare(self, plans):
        need(not self.frozen and not self.released and self.cap.phase == self.phase,
             "Registry prepares exactly one current pose")
        cap, b = self.cap, self.bpy
        specifications, keys = {}, set()
        for plan in plans:
            for slot, (entry, _, _) in enumerate(plan.placements):
                need(entry not in self.entries, "One canonical slot per view required")
                case_key = cap.entry_views[entry][0]
                pieces = tuple(cap.render_catalog.pieces(case_key, entry))
                need(len({p.key for p in pieces}) == len(pieces), "Unique source piece identities required")
                rows = []
                for piece in pieces:
                    key = self.mesh_key(piece)
                    instance = (slot, piece.key, key)
                    specifications.setdefault(instance, (piece, case_key))
                    keys.add(key)
                    rows.append((instance, piece))
                self.entries[entry] = (slot, rows)
        need(0 < len(keys) <= MAX_MESHES and 0 < len(specifications) <= MAX_INSTANCES
             and len(specifications)+2*len(keys) <= MAX_OWNERS, "Declared pose residency exceeds object/mesh bounds")
        cap._ensure_slots(max(slot for slot, _, _ in specifications)+1)
        for slot in cap._slots:
            native = list(slot["lights"])
            for light in native:
                changed_bool(light, "hide_render", False)  # Cold setup only.
            slot["lights"] = [ResidentLightHandle(light) for light in native]
        for i, slot in enumerate(cap._slots):
            cap.tile_lights[i] = slot["lights"]
            for handle in slot["lights"]:
                self.light_bindings[pointer(handle.native)] = (pointer(handle.native.data), i)
        for instance, (piece, case_key) in specifications.items():
            slot, _, key = instance
            mesh = cap._mesh(key, piece.prototype, list(piece.materials))
            if key not in self.mesh_bindings:
                cap.render_catalog.prepare_mesh(piece, mesh, cap.base_cases[case_key])
                self.mesh_bindings[key] = pointer(mesh)
                self.mesh_materials[pointer(mesh)] = tuple(pointer(m) for m in mesh.materials)
            ob = self.own_object(piece.prototype.copy(), "registry_instance", slot=slot, piece=piece.key,
                mesh=pointer(mesh), prototype_mesh=pointer(piece.prototype.data))
            cap._slots[slot]["collection"].objects.link(ob)
            cap._park(ob)  # Qualified override-storage retirement; cold setup only.
            ob.data = mesh
            for material in ob.material_slots:
                need(material.link == "DATA", "Cold instance requires shared DATA bindings")
            changed_bool(ob, "hide_render", False)
            self.instances[instance] = ResidentObjectHandle(ob)
        from mathutils import Matrix
        camera = tuple(tuple(float(v) for v in row) for row in cap.cam.cam.matrix_world)
        self.camera_state = (camera, float(cap.cam.cam.data.clip_start))
        for key, (mesh, _, _) in cap.tile_geometry.items():
            low = [min(float(v.co[i]) for v in mesh.vertices) for i in range(3)]
            high = [max(float(v.co[i]) for v in mesh.vertices) for i in range(3)]
            location, depth = parking_translation((low, high), camera, float(cap.cam.cam.data.clip_start))
            for copy in range(2):
                ob = self.own_object(b.data.objects.new("CAT_Resident_Keeper", mesh), "registry_keeper", copy=copy, mesh=pointer(mesh))
                cap.s.collection.objects.link(ob)
                ob.matrix_world = Matrix.Translation(location)
                for flag in VISIBILITY:
                    changed_bool(ob, flag, flag == "visible_camera")
                changed_bool(ob, "hide_render", False)
                self.keepers[pointer(ob)] = ob
                self.keeper_matrices[pointer(ob)] = tuple(tuple(float(v) for v in row) for row in ob.matrix_world)
                self.keeper_bounds[pointer(ob)] = (low, high)
        self.frozen = True
        self.expected_users = {pointer(mesh): mesh.users for mesh, _, _ in cap.tile_geometry.values()}
        return self.validate()

    @timed
    def select(self, entries):
        need(self.frozen and not self.released and self.cap.phase == self.phase, "Current frozen pose registry required")
        cap = self.cap
        for handle in self.instances.values():
            if not handle.hide_render:
                handle.hide_render = True
        cap.tiles.clear()
        for slot in cap._slots:
            slot["objects"], slot["pieces"], slot["keys"] = [], {}, {}
        for index, entry in enumerate(entries):
            slot, rows = self.entries[entry]
            need(slot == index, "Resident views must retain their original canonical slot")
            objects = {piece.key: self.instances[instance] for instance, piece in rows}
            cap._slots[slot]["objects"] = list(objects.values())
            cap._slots[slot]["pieces"] = {piece.key: piece for _, piece in rows}
            cap.tiles[slot] = objects
        return self.validate()

    @timed
    def _memberships(self, targets):
        return fresh_collection_memberships(self.bpy.data, targets)

    @timed
    def _structural_memberships(self, *, partial):
        """Full native checks and their fresh local membership evidence."""
        need(not self.released and self.cap.phase == self.phase, "Current unreleased registry required")
        live = {pointer(ob): ob for ob in self.bpy.data.objects}
        lights = [ob for ob in self.cap._owned["objects"].values() if ob.type == "LIGHT"]
        memberships = self._memberships(set(self.owners) | {pointer(ob) for ob in lights})
        for p, info in self.owners.items():
            ob = live.get(p)
            need(ob is not None and ob.library is None and not ob.use_fake_user and not ob.use_extra_user
                 and ob.users == len(memberships[p])
                 and ob.parent is None and not ob.constraints and not ob.modifiers,
                 "Resident object acquired foreign ownership or structural state")
            allowed = (self.cap.s.collection,) if info["kind"] == "registry_keeper" else (self.cap._slots[info["slot"]]["collection"],)
            need(memberships[p] == allowed or (partial and not memberships[p]),
                 "Resident object collection binding changed")
            permitted = {info["mesh"]}
            if partial:
                permitted.update((info.get("prototype_mesh", 0), pointer(self.cap._parking)))
            need(pointer(ob.data) in permitted, "Resident owner changed its fixed Mesh binding")
            if not partial:
                need(ob.hide_render is False and all(s.link == "DATA" for s in ob.material_slots),
                     "Resident native hide or DATA link changed")
        # Include lights even when setup failed before the final binding table.
        owned_collections = set(self.cap._owned["collections"])
        source_light_data = {pointer(ob.data) for ob in self.cap.source_lights}
        for ob in lights:
            need(ob.library is None and not ob.use_fake_user and not ob.use_extra_user
                 and ob.parent is None and not ob.constraints and not ob.modifiers
                 and ob.users == len(memberships[pointer(ob)])
                 and (memberships[pointer(ob)] == (self.cap.s.collection,) or (partial and not memberships[pointer(ob)])),
                 "Resident light acquired foreign structural owners")
            allowed_data = set(self.cap._owned["lights"]) | (source_light_data if partial else set())
            need(pointer(ob.data) in allowed_data, "Resident light acquired an undeclared data ID")
            for field in ("receiver_collection", "blocker_collection"):
                linked = pointer(getattr(ob.light_linking, field))
                need(linked in owned_collections or (partial and linked == 0), "Resident light acquired a foreign link")
        return memberships

    def structural_preflight(self, *, partial=False):
        """Check every owned object before any cleanup mutation, including failed setup."""
        self._structural_memberships(partial=partial)
        return dict(complete=True, partial=partial, checked_objects=len(self.owners))

    @timed
    def validate(self):
        need(self.frozen and not self.released and self.cap.phase == self.phase, "Frozen current pose required")
        memberships = self._structural_memberships(partial=False)
        for handle in self.instances.values():
            need(pointer(handle.native.data) == handle._data and all(s.link == "DATA" for s in handle.native.material_slots),
                 "Frozen resident data/material link changed")
            need(all(bool(getattr(handle.native, n)) == (False if handle.hide_render else handle._desired[n]) for n in VISIBILITY),
                 "Actual ray visibility disagrees with explicit slot policy")
        for ob in self.keepers.values():
            need(all(bool(getattr(ob, n)) == (n == "visible_camera") for n in VISIBILITY), "Keeper ray isolation changed")
            need(tuple(tuple(float(v) for v in row) for row in ob.matrix_world) == self.keeper_matrices[pointer(ob)],
                 "Keeper parking matrix changed")
        camera = tuple(tuple(float(v) for v in row) for row in self.cap.cam.cam.matrix_world)
        need((camera, float(self.cap.cam.cam.data.clip_start)) == self.camera_state,
             "Keeper parking camera changed")
        direction = [-camera[i][2] for i in range(3)]
        for p, bounds in self.keeper_bounds.items():
            matrix = self.keeper_matrices[p]
            depth = max(sum((bounds[(bits >> i)&1][i]+matrix[i][3]-camera[i][3])*direction[i]
                            for i in range(3)) for bits in range(8))
            need(depth < -self.camera_state[1], "Native keeper geometry is not behind the current camera")
        keeper_counts = Counter(info["mesh"] for info in self.owners.values() if info["kind"] == "registry_keeper")
        need(set(keeper_counts) == set(self.mesh_materials) and all(n == 2 for n in keeper_counts.values()),
             "Every resident Mesh requires exactly two independent keepers")
        for mesh, _, _ in self.cap.tile_geometry.values():
            need(mesh.users == self.expected_users[pointer(mesh)], "Frozen resident Mesh reference count changed")
            need(tuple(pointer(m) for m in mesh.materials) == self.mesh_materials[pointer(mesh)],
                 "Frozen resident Mesh material table changed")
        for slot in self.cap._slots:
            for handle in slot["lights"]:
                ob = handle.native
                data, index = self.light_bindings[pointer(ob)]
                expected_collection = self.cap._slots[index]["collection"]
                need(pointer(ob.data) == data and ob.hide_render is False and ob.parent is None
                     and not ob.constraints and not ob.modifiers and not ob.use_fake_user and not ob.use_extra_user
                     and memberships[pointer(ob)] == (self.cap.s.collection,) and ob.users == 1
                     and ob.light_linking.receiver_collection == expected_collection
                     and ob.light_linking.blocker_collection == expected_collection
                     and float(ob.data.energy) == (0. if handle.hide_render else handle._energy),
                     "Resident light identity, links, owner or energy changed")
        return dict(complete=True, phase=self.phase, meshes=len(self.mesh_bindings),
            instances=len(self.instances), keepers=len(self.keepers), native_hide_render=False,
            relationships_frozen=True, one_pose_only=True, quality_equivalence_verified=False)

    @timed
    def ownership(self, meshes):
        # Always a fresh complete pass; never retain an index across mutations.
        by_mesh = {pointer(mesh): [] for mesh in meshes}
        for ob in self.bpy.data.objects:
            key = pointer(getattr(ob, "data", None))
            if key in by_mesh:
                p = pointer(ob)
                by_mesh[key].append(dict(pointer=p, name=ob.name,
                    classification=self.owners[p]["kind"] if p in self.owners else "foreign_object"))
        rows = []
        for mesh in meshes:
            users = by_mesh[pointer(mesh)]
            rows.append(dict(pointer=pointer(mesh), name=mesh.name, users=mesh.users,
                use_fake_user=bool(mesh.use_fake_user), users_minus_object_owners=mesh.users-len(users), owners=users))
        return rows


class ResidentCaptureMixin:
    """Only policy hooks; inherited camera/render/fields/streaming code is unchanged."""
    def _stream(self, consume, *, mode, **kwargs):
        need(mode == "pbr2x", "Resident policy supports original PBR2x only")
        return super()._stream(consume, mode=mode, **kwargs)

    def _render_arm(self, plan, boxes, arm, active, **kwargs):
        need(arm == "pbr2x", "Resident policy supports original PBR2x arm only")
        return super()._render_arm(plan, boxes, arm, active, **kwargs)

    def _stage_pool(self, entries):
        self.stage("before_pool", requested_contexts=len(entries), **self.stats())
        if not hasattr(self, "resident_registry"):
            import bpy
            from view_batch import plan_batches
            boxes = self._boxes(list(self.entry_views))
            plans = plan_batches(boxes, width=self.tile_width, max_pixels=self.max_pixels, max_entries=self.max_contexts)
            self.resident_registry = ResidentGeometryRegistry(self, bpy)
            started = time.monotonic()
            self.resident_registry.prepare(plans)
            self.resident_prewarm_seconds = time.monotonic()-started
        self.resident_registry.select(entries)
        self.stage("after_pool", requested_contexts=len(entries), **self.stats())

    def snapshot(self, frame):
        need(not hasattr(self, "resident_registry"), "Resident prototype supports one pose only; next snapshot refused")
        return super().snapshot(frame)

    def stats(self):
        rows = super().stats()
        registry = getattr(self, "resident_registry", None)
        if registry is not None:
            rows.update(resident_registry_instances=len(registry.instances), resident_registry_keepers=len(registry.keepers),
                resident_registry_objects=len(registry.owners), resident_registry_meshes=len(registry.mesh_bindings),
                resident_registry_frozen=registry.frozen, resident_registry_released=registry.released,
                resident_prewarm_seconds=getattr(self, "resident_prewarm_seconds", None), resident_one_pose_only=True,
                resident_registry_timings=registry.timings, timings_scope="Inclusive nested spans; do not sum")
        return rows

    def _mesh_owners(self, meshes):
        registry = getattr(self, "resident_registry", None)
        return registry.ownership(meshes) if registry is not None else super()._mesh_owners(meshes)

    def _preflight_parking(self):
        if self._parking is not None:
            self._resident_mesh_check([self._parking], parking=True, allow_users=True)

    def _resident_mesh_check(self, meshes, *, parking=False, allow_users):
        protected = self._protected_geometry() | self._protected["meshes"]
        need(len({pointer(m) for m in meshes}) == len(meshes), "Unique owned Mesh set required")
        for mesh in meshes:
            need(pointer(mesh) in self._owned["meshes"] and pointer(mesh) not in protected
                 and not mesh.use_extra_user and (parking or mesh != self._parking), "Refuse unowned/protected registry Mesh")
        rows = self._mesh_owners(meshes)
        need(all(not r["use_fake_user"] and r["users_minus_object_owners"] == 0
                 and all(o["classification"] in ("registry_instance", "registry_keeper") for o in r["owners"])
                 and (allow_users or r["users"] == 0) for r in rows), "Registry Mesh acquired foreign users")
        return rows

    def _preflight_meshes(self, meshes, *, allow_slots):
        return self._resident_mesh_check(meshes, allow_users=allow_slots)

    def assert_render_isolation(self):
        registry = getattr(self, "resident_registry", None)
        if registry is None:
            return super().assert_render_isolation()
        registry.validate()
        allowed = set(registry.owners) | {pointer(x) for x in self.clones.values()}
        need(not [ob.name for ob in self.s.objects if ob.type in ("MESH", "CURVE")
                  and not ob.hide_render and pointer(ob) not in allowed], "Unexpected visible source geometry")

    def _release_meshes(self, next_phase=None):
        registry = getattr(self, "resident_registry", None)
        if registry is None:
            return super()._release_meshes(next_phase)
        if registry.released:
            return dict(complete=True, already_released=True)
        started = time.monotonic()
        need(getattr(self, "render_backend", None) is None, "Close the render backend before resident parking")
        if registry.frozen:
            registry.validate()
        else:
            registry.structural_preflight(partial=True)
        import bpy
        meshes = [v[0] for v in self.tile_geometry.values()]
        mesh_ids = [pointer(m) for m in meshes]
        self._preflight_meshes(meshes, allow_slots=True)
        self._preflight_parking()
        for p in registry.owners:
            self._park(self._owned["objects"][p])  # Cold post-backend cleanup only.
        self._preflight_meshes(meshes, allow_slots=False)
        if meshes:
            bpy.data.batch_remove(ids=tuple(meshes))
        for mesh in mesh_ids:
            self._owned["meshes"].pop(mesh)
        self.tile_geometry.clear()
        self.tiles.clear()
        for slot in self._slots:
            slot["objects"], slot["pieces"], slot["keys"] = [], {}, {}
        registry.released = True
        registry.timings["cleanup"] = dict(calls=1, seconds=time.monotonic()-started)


def capture_class():
    """Import Blender/source constructors only after the caller's START gate."""
    from hybrid_batch import FullHybridFaceBatchCapture
    class ResidentFullPool(ResidentCaptureMixin, FullHybridFaceBatchCapture):
        pass
    return ResidentFullPool
