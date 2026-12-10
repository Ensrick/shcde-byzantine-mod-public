"""Bounded pool/source lifecycle controls; fake Blender, actual planner/codec.

RNA decomposition, native shader/compositor output and RAM are not emulated.
The owning Root must run the finite actual controls before any qualification.
"""
import ast
import copy
from contextlib import contextmanager
import gc
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
from types import MethodType, SimpleNamespace as NS
import unittest
from unittest.mock import patch
import weakref

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from native_packet import encode
from test_view_batch import FakeMatrix, view


class IDs(dict):
    def __iter__(self):
        return iter(self.values())
    def __getitem__(self, key):
        if isinstance(key, str):
            return next(item for item in self.values() if item.name == key)
        return super().__getitem__(key)


objects, meshes, collections, light_data = IDs(), IDs(), IDs(), IDs()


class LightData:
    count = 10000
    def __init__(self):
        LightData.count += 1
        self.pointer, self.users = LightData.count, 0
        light_data[self.pointer] = self
    def as_pointer(self):
        return self.pointer
    def copy(self):
        return LightData()


class Links(list):
    def __contains__(self, key):
        return any(item.name == key for item in self) if isinstance(key, str) else super().__contains__(key)
    def link(self, item):
        self.append(item)
    def unlink(self, item):
        self.remove(item)


class ObjectLinks(Links):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
    def link(self, item):
        super().link(item)
        item.users_collection.append(self.owner)
    def unlink(self, item):
        super().unlink(item)
        item.users_collection.remove(self.owner)


class Collection:
    count = 20000
    def __init__(self, name):
        Collection.count += 1
        self.pointer, self.name = Collection.count, name
        self.objects, self.children = ObjectLinks(self), Links()
        collections[self.pointer] = self
    def as_pointer(self):
        return self.pointer
    @property
    def users(self):
        return sum(self in item.children for item in collections)+sum(
            getattr(ob.light_linking, field, None) == self for ob in objects
            for field in ("receiver_collection", "blocker_collection"))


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
        self.name, self.use_fake_user = "mesh"+str(self.pointer), False
        meshes[self.pointer] = self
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
        objects[self.pointer] = self
        self.name, self.type, self.hide_render = "owned", "MESH", True
        self.light_linking = NS(receiver_collection=None, blocker_collection=None)
        self.users_collection, self.material_slots = [], []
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
    def users(self):
        return len(self.users_collection)
    @property
    def data(self):
        return self._data
    @data.setter
    def data(self, value):
        if value is None and self.type != "EMPTY":
            return  # Actual4.4.0 rna_Object_data_set: None ignored for MESH.
        if self._data is not None:
            self._data.users -= 1
        self._data = value
        if value is not None:
            value.users += 1
        self.material_slots = [NS(link="OBJECT", material=material)
                               for material in getattr(value, "materials", ())]
    def copy(self):
        result = Object(self.data)
        result.type = self.type
        result.light_linking = NS(receiver_collection=self.light_linking.receiver_collection,
                                  blocker_collection=self.light_linking.blocker_collection)
        result.matrix_world = self.matrix_world.copy()
        return result


removed = []
deletion_calls = []
def remove_mesh(mesh):
    deletion_calls.append((mesh.pointer, mesh.users))
    removed.append(mesh.as_pointer())
    meshes.pop(mesh.pointer, None)


def batch_remove(*, ids):
    for item in ids:
        if isinstance(item, Object):
            deletion_calls.append((item.pointer, item.users))
            if item._data is not None:
                item._data.users -= 1  # ID deletion is not RNA data=None.
            objects.pop(item.pointer)
            for collection in list(item.users_collection):
                collection.objects.unlink(item)
        elif isinstance(item, Mesh):
            remove_mesh(item)
        elif isinstance(item, Collection):
            collections.pop(item.pointer)
        elif isinstance(item, LightData):
            deletion_calls.append((item.pointer, item.users))
            light_data.pop(item.pointer)
        else:
            raise AssertionError(type(item))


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
        self.s.collection = Collection("root"+str(Collection.count))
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


for name in ("Sprite_Key", "Sprite_Fill"):
    light = Object(LightData())
    light.name, light.type = name, "LIGHT"
fake_bpy = NS(data=NS(images=None, objects=objects, meshes=meshes, collections=collections,
    lights=light_data, batch_remove=batch_remove))
meshes.new = lambda name: Mesh()
meshes.remove = remove_mesh
collections.new = Collection
tiled = NS(tile_material=lambda cap, key, material: (material, None), restore_single=restore_single)
staged = NS(StagedNativeCapture=Stage,
            efficient=NS(speed_capture=NS(cache=NS(frozen=NS(TiledCapture=tiled)))))
def full_guard_boundary(_, *, memo_guard_images=False):
    if memo_guard_images is not True:
        raise AssertionError("Full production pool must opt into scoped image guard reuse")
    return FullSource


spec = importlib.util.spec_from_file_location("bounded_pool_under_test", HERE/"hybrid_batch.py")
pool = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {"bpy": fake_bpy, "mathutils": NS(Matrix=FakeMatrix),
    "view_batch": view, "selective": NS(SelectiveCapture=Source, staged=staged),
    "assembly_probe": NS(full_capture_class=full_guard_boundary), "native_mask": NS(copy_mask=lambda m: None)}):
    spec.loader.exec_module(pool)


def capture(directory="unused", **kwargs):
    cap = pool.create_capture({}, directory, encoder=encode, **kwargs)
    cap.cleanup_reports = []
    cap._cleanup_receipt = lambda report: cap.cleanup_reports.append(copy.deepcopy(report))
    return cap


def real_slot(cap, *, fail_link=False):
    collection = cap._own("collections", Collection("pool"+str(Collection.count)))
    cap.s.collection.children.link(collection)
    if fail_link:
        collection.objects.link = lambda ob: (_ for _ in ()).throw(RuntimeError("injected link failure"))
    slot = dict(objects=[], keys={}, collection=collection, lights=[])
    cap._slots.append(slot)
    cap._ensure_slots = lambda count: None
    return slot


def binding_writes(target, events, *, fresh_rna_wrapper=False):
    """Count actual staging setter calls; native dependency-graph effects are not emulated."""
    original = Object.data
    class Slot:
        def __init__(self, slot):
            self._link, self.material = slot.link, slot.material
        @property
        def link(self):
            return self._link
        @link.setter
        def link(self, value):
            events.append(("link", value))
            self._link = value
    class MeshRNA:
        def __init__(self, mesh):
            self.mesh = mesh
        def as_pointer(self):
            return self.mesh.as_pointer()
        def __getattr__(self, name):
            return getattr(self.mesh, name)
    def read(ob):
        data = original.fget(ob)
        return MeshRNA(data) if ob is target and data is not None and fresh_rna_wrapper else data
    def write(ob, value):
        if ob is target:
            events.append(("data", value.as_pointer() if value is not None else None))
        original.fset(ob, value)
        if ob is target:
            ob.material_slots = [Slot(slot) for slot in ob.material_slots]
    target.material_slots = [Slot(slot) for slot in target.material_slots]
    return patch.object(Object, "data", property(read, write))


@contextmanager
def dormant_object_materials(target, hidden, *, failure=None, links=None):
    """Model actual inactive Object.mat retention, independent of DATA slots.

    Unlike the old simple fake slot, assigning empty Mesh.data does not delete
    hidden Object.mat. Native cfb13a fixture independently establishes this.
    """
    native = Object.data
    hidden = list(hidden)
    links = list(links or ["DATA"]*len(hidden))
    events, failed = [], [False]
    def inject(kind,index,value):
        if failure == kind and not failed[0] and (index==len(hidden)-1 or kind.startswith("data")):
            failed[0]=True
            raise RuntimeError("injected "+kind)
    class Slot:
        def __init__(self,index):self.index=index
        @property
        def link(self):return links[self.index]
        @link.setter
        def link(self,value):
            if failure=="capture_restore_before" and not failed[0] and value=="DATA":
                failed[0]=True;raise RuntimeError("injected capture_restore_before")
            links[self.index]=value;events.append(("link",self.index,value))
            if value=="DATA" and hidden[self.index] is None:inject("restore_link",self.index,value)
        @property
        def material(self):
            if failure=="capture_material_get" and not failed[0] and self.link=="OBJECT":
                failed[0]=True;raise RuntimeError("injected capture_material_get")
            return hidden[self.index] if self.link=="OBJECT" else target.data.materials[self.index]
        @material.setter
        def material(self,value):
            if self.link=="OBJECT":hidden[self.index]=value
            else:target.data.materials[self.index]=value
            events.append(("material",self.index,value))
            if value is None:inject("clear_material",self.index,value)
    def read(obj):return native.fget(obj)
    def write(obj,value):
        if obj is target and failure=="rollback_data_ignored" and failed[0] and value is before_data:
            events.append(("ignored_rollback_data",value));return
        if obj is target:inject("data_before",0,value)
        native.fset(obj,value)
        if obj is target:
            obj.material_slots=[Slot(index) for index in range(len(value.materials))]
            if failure=="rollback_data_ignored" and not failed[0]:
                failed[0]=True;raise RuntimeError("injected data_after")
            inject("data_after",0,value)
    before=target.material_slots;before_data=target.data
    target.material_slots=[Slot(index) for index in range(len(target.data.materials))]
    try:
        with patch.object(Object,"data",property(read,write)):
            yield NS(hidden=hidden,links=links,events=events,failed=failed)
    finally:
        target.material_slots=(before if target.data is before_data else
            [NS(link="DATA",material=value) for value in target.data.materials])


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
            ob=NS(hide_render=True)
            ob.as_pointer=lambda ob=ob:id(ob)
            cap._slots.append(dict(objects=[ob], lights=[]))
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


def varied_stream(cap):
    cap = prepare_stream(cap)
    render = cap._render_arm
    ranks = {entry: index+1 for index, entry in enumerate(cap.entry_views)}
    cap._boxes = lambda entries: {entry: (5 if cap.cam.W == 64 else 10,
        5 if cap.cam.H == 64 else 10, 6, 6) for entry in entries}
    def varied(plan, boxes, arm, active):
        result, report = render(plan, boxes, arm, active)
        for entry, record in result.items():
            record["origin"] = tuple(boxes[entry][:2])
            record["rgba"][:, :, :3] *= np.float32(.3+ranks[entry]/200)
            if arm != "color1x":
                record["depth"] += np.float32(ranks[entry]/1000)
                record["team"] *= np.float32(.5+ranks[entry]/200)
        return result, report
    cap._render_arm = varied
    return cap


def original_stream():
    path = "runtime/cataphract-fast-export-20261102/hybrid_batch.py"
    source = subprocess.run(["git", "show", "93413c42eb45f2eaefa5296420c74f40a24831b0:"+path],
        cwd=HERE.parents[1], check=True, capture_output=True).stdout
    assert hashlib.sha256(source).hexdigest() == "3cc284ea9d27c1694523f126fbf923e92439b9964ac24478f9c936beb1867fbb"
    cls = next(node for node in ast.parse(source).body if isinstance(node, ast.ClassDef) and node.name == "_Pool")
    method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == "stream_views")
    namespace = dict(pool.__dict__)
    exec(compile(ast.Module(body=[method], type_ignores=[]), path+"@93413c42", "exec"), namespace)
    return namespace["stream_views"]


class PoolTests(unittest.TestCase):
    def test_explicit_backend_pose_handshake_wraps_actual_snapshot_release_and_preparation(self):
        cap=capture(selected=["horse_Bay"]);cap.snapshot(96);events=[]
        release=cap._release_snapshots
        def snapshots():events.append(("release",cap.phase));release()
        cap._release_snapshots=snapshots
        cap.render_backend=NS(allows_pose_transition=True,
            begin_pose=lambda frame:events.append(("begin",frame,cap.phase)),
            end_pose=lambda frame:events.append(("end",frame,cap.phase)))
        cap.snapshot(97)
        self.assertEqual(events,[("begin",97,96),("release",96),("end",97,97)])
        before=dict(cap.clones)
        def refuse(frame):raise RuntimeError("idle/ownership park refused")
        cap.render_backend.begin_pose=refuse
        with self.assertRaisesRegex(RuntimeError,"park refused"):cap.snapshot(98)
        self.assertEqual(cap.phase,97);self.assertEqual(cap.clones,before)

    def test_active_backend_blocks_pool_and_pose_deletion_before_any_release(self):
        cap=capture(selected=["horse_Bay"])
        cap.snapshot(96);before=dict(cap.clones);releases=[]
        cap._release_meshes=lambda *args:releases.append(args)
        cap.render_backend=object()
        with self.assertRaisesRegex(RuntimeError,"active render backend.*pool deletion"):
            cap.close()
        with self.assertRaisesRegex(RuntimeError,"active render backend.*snapshot deletion"):
            cap.snapshot(97)
        self.assertEqual(releases,[])
        self.assertEqual(cap.clones,before)
        self.assertEqual(cap.phase,96)
        self.assertFalse(cap._closed)

    def test_default_packets_metadata_and_fields_match_original93413_method(self):
        original = original_stream()
        selected = ["core_lamellar_steel", "horse_Bay"]
        for mode in ("pbr2x", "hybrid1x"):
            old, current = [], []
            def collect(rows):
                return lambda key, face, packet, info, fields, extras: rows.append((key, face, packet,
                    copy.deepcopy(info), tuple(value.tobytes() for value in fields), extras["representation"]))
            baseline = varied_stream(capture(selected=selected, max_contexts=3, tile_width=64))
            candidate = varied_stream(capture(selected=selected, max_contexts=3, tile_width=64))
            MethodType(original, baseline)(collect(old), mode=mode)
            candidate.stream_views(collect(current), mode=mode)
            self.assertEqual(current, old)
            self.assertEqual(len(current), 16)

    def test_raw_fields_feed_actual_queue_and_spool_without_pool_encoding_or_owner_freeze(self):
        from packet_pipeline import PacketEncodePipeline
        from phase_spool import PhaseSpool
        selected = ["core_lamellar_steel", "horse_Bay"]
        baseline = varied_stream(capture(selected=selected, max_contexts=3, tile_width=64))
        expected = {}
        baseline.stream_views(lambda key, face, packet, *args: expected.__setitem__((key, face), packet))
        cap = varied_stream(capture(selected=selected, max_contexts=3, tile_width=64))
        cap.encode = lambda *args: self.fail("Raw delivery must never encode in the pool")
        class Bank:
            def __init__(self, key): self.key, self.count, self.rows = key, 16, []
            def add(self, slot, packet):
                self.assert_slot(slot); self.rows.append((slot, packet)); self.count += 1
            def assert_slot(self, slot):
                if slot != self.count: raise RuntimeError("Noncontiguous fixture slot")
            def flush(self): pass
        writers, calls = {key:Bank(key) for key in selected}, []
        work = HERE.parents[1]/"_work/cataphract-fast-export-20261102/raw_fields_source"
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as directory:
            with PhaseSpool(writers, 2, Path(directory)/"phase.spool", {key:b"CLY1" for key in selected}) as spool:
                def queued_encoder(*args, **kwargs): calls.append(1); return encode(*args, **kwargs)
                with PacketEncodePipeline(encoder=queued_encoder, sink=spool.accept, max_pending=3) as queue:
                    def consume(identity, rgba, depth, team, origin, metadata):
                        self.assertEqual((identity[1], metadata["phase"]), (96, 96))
                        self.assertEqual(metadata["scale"], 2)
                        self.assertIs(type(origin), tuple)
                        for value in (rgba, depth, team):
                            self.assertEqual(value.dtype, np.float32)
                            self.assertFalse(value.flags.writeable)
                            self.assertTrue(value.base.flags.writeable)
                        queue.submit((identity[0], 2, identity[2]), rgba, depth, team, origin)
                        rgba.base[:] = 0  # Queue has already copied; borrowed owning arrays remain writable.
                    report = cap.stream_fields(consume)
                self.assertFalse(any(writer.rows for writer in writers.values()))
                receipt = spool.finish()
            self.assertEqual(receipt["packets"], 16)
            for key, writer in writers.items():
                self.assertEqual(writer.rows, [(16+face, expected[key, face]) for face in range(8)])
        self.assertEqual((len(calls), report["views"], report["synchronous_encode_seconds"]), (16, 16, 0.))
        gc.collect()
        self.assertFalse(any(ref() is not None for ref in cap.previous))

    def test_raw_consumer_failure_restores_controls_then_caller_closes_real_owned_pool(self):
        cap = prepare_stream(capture(selected=["horse_Bay"], max_contexts=1, tile_width=64))
        real_slot(cap)
        cap._stage_pool = MethodType(pool._Pool._stage_pool, cap)
        before = copy.deepcopy(cap.cfg), vars(cap.s.render).copy(), cap.cam.cam.data.ortho_scale
        source, clone = cap.sources["body"].data, cap.clones["body"].data
        def fail(*args): raise RuntimeError("Injected raw consumer failure")
        try:
            with self.assertRaisesRegex(RuntimeError, "raw consumer failure"):
                cap.stream_fields(fail)
            self.assertEqual((cap.cfg, vars(cap.s.render), cap.cam.cam.data.ortho_scale), before)
            self.assertFalse(cap._closed or cap.fields.mute)
            self.assertTrue(all(not light.hide_render for light in cap.source_lights))
        finally:
            result = cap.close()  # Same caller-owned lifecycle as native source bookends.
        self.assertEqual(result["remaining_owned_ids"], 0)
        self.assertEqual((source.users, clone.users), (1, 1))

    def test_actual_slot_builder_copies_root_lights_and_closes_dependency_ids(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        source_ids = {ob.as_pointer(): (ob.data.as_pointer(), ob.data.users) for ob in cap.source_lights}
        cap.snapshot(96)
        cap._ensure_slots(1)
        slot = cap._slots[0]
        self.assertEqual(len(slot["lights"]), 2)
        for light in slot["lights"]:
            self.assertEqual(light.users_collection, [cap.s.collection])
            self.assertIs(light.light_linking.receiver_collection, slot["collection"])
            self.assertIs(light.light_linking.blocker_collection, slot["collection"])
            self.assertEqual(light.data.users, 1)
        self.assertEqual(slot["collection"].users, 5)
        cap._stage_pool([next(iter(cap.entry_views))])
        report = cap.close()
        self.assertEqual(report["removed"]["objects"], 3)
        self.assertEqual(report["removed"]["lights"], 2)
        self.assertEqual(report["remaining_owned_ids"], 0)
        self.assertEqual({ob.as_pointer(): (ob.data.as_pointer(), ob.data.users) for ob in cap.source_lights}, source_ids)

    def test_actual_mesh_none_semantics_then_valid_parking_releases_phase_meshes(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        entry = next(iter(cap.entry_views))
        cap._stage_pool([entry])
        ob, cached = slot["objects"][0], slot["objects"][0].data
        pointer, source = ob.as_pointer(), cap.sources["body"].data
        ob.data = None
        self.assertIs(ob.data, cached)
        self.assertEqual(cached.users, 1)
        for phase in (97, 96):
            cap.snapshot(phase)
            self.assertIs(ob.data, cap._parking)
            self.assertEqual(cap._parking.users, 1)
            self.assertEqual(cap.tile_geometry, {})
            cap._stage_pool([entry])
            self.assertEqual(ob.as_pointer(), pointer)
        self.assertIs(cap.sources["body"].data, source)
        self.assertTrue(all(report["complete"] for report in cap.cleanup_reports))
        self.assertTrue(all(row["users"] == 0 for report in cap.cleanup_reports
                            for row in report["after_parking"]))

    def test_real_cache_eviction_preserves_slot_id_complete_mesh_and_source(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        entries = list(cap.entry_views)
        cap.tile_material = lambda entry, material: (Material(1 if entry == entries[0] else 2), None)
        cap._stage_pool([entries[0]])
        ob, first = slot["objects"][0], slot["objects"][0].data
        cap._stage_pool([entries[1]])
        self.assertIs(slot["objects"][0], ob)
        self.assertIsNot(ob.data, first)
        self.assertIn((first.pointer, 0), deletion_calls)
        self.assertEqual(ob.data.uvs, cap.clones["body"].data.uvs)
        self.assertEqual(ob.data.normals, cap.clones["body"].data.normals)
        self.assertEqual(len(cap.tile_geometry), 1)

    def test_stage_foreign_owner_refuses_before_parking_or_slot_key_mutation(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        entries = list(cap.entry_views)
        cap._stage_pool([entries[0]])
        ob, mesh = slot["objects"][0], slot["objects"][0].data
        Object(mesh)
        before_keys, before_deletes = slot["keys"].copy(), len(deletion_calls)
        with self.assertRaisesRegex(RuntimeError, "external users"):
            cap._stage_pool([entries[1]])
        self.assertIs(ob.data, mesh)
        self.assertEqual(slot["keys"], before_keys)
        self.assertEqual(len(deletion_calls), before_deletes)
        self.assertIsNone(cap._parking)

    def test_later_nonpool_owner_refuses_before_any_cache_deletion_or_parking(self):
        cap = capture(selected=["horse_Bay"], max_contexts=2)
        cap.snapshot(96)
        source = cap.clones["body"]
        first = cap._mesh((1,), source, [Material(1)])
        later = cap._mesh((2,), source, [Material(2)])
        foreign = Object(later)
        foreign.name = "nonpool owner"
        before = len(deletion_calls)
        with self.assertRaisesRegex(RuntimeError, "external users"):
            cap._release_meshes(97)
        self.assertEqual(len(deletion_calls), before)
        self.assertEqual(len(cap.tile_geometry), 2)
        self.assertIsNone(cap._parking)
        row = cap.cleanup_reports[-1]["before"][1]
        self.assertEqual(row["owners"][0]["name"], "nonpool owner")
        self.assertEqual(row["owners"][0]["classification"], "nonpool_object")
        self.assertNotIn(first.pointer, removed)

    def test_pool_cannot_claim_current_native_snapshot_object_as_new_owned_id(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        clone = cap.clones["body"]
        self.assertNotIn(clone.pointer, cap._protected["objects"])
        with self.assertRaisesRegex(RuntimeError, "not a new owned ID"):
            cap._own("objects", clone)
        self.assertNotIn(clone.pointer, cap._owned["objects"])

    def test_link_failure_registers_copy_before_failure_and_close_releases_only_pool(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap, fail_link=True)
        native = cap.clones["body"].data
        with self.assertRaisesRegex(RuntimeError, "injected link"):
            cap._stage_pool([next(iter(cap.entry_views))])
        self.assertEqual(len(slot["objects"]), 1)
        self.assertEqual(native.users, 2)
        report = cap.close()
        self.assertTrue(report["complete"])
        self.assertEqual(report["remaining_owned_ids"], 0)
        self.assertEqual(native.users, 1)
        self.assertNotIn(native.pointer, removed)

    def test_close_twice_parks_then_deletes_owned_ids_preserving_sources(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        cap._stage_pool([next(iter(cap.entry_views))])
        source, clone = cap.sources["body"].data, cap.clones["body"].data
        owned_object = slot["objects"][0].pointer
        report = cap.close()
        self.assertEqual(report["remaining_owned_ids"], 0)
        self.assertNotIn(owned_object, objects)
        self.assertEqual((source.users, clone.users), (1, 1))
        self.assertNotIn(source.pointer, removed)
        self.assertNotIn(clone.pointer, removed)
        count = len(deletion_calls)
        self.assertTrue(cap.close()["already_closed"])
        self.assertEqual(len(deletion_calls), count)

    def test_foreign_sentinel_owner_refuses_before_any_delete(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        cap._stage_pool([next(iter(cap.entry_views))])
        cap._release_meshes()
        foreign = Object(cap._parking)
        before = len(deletion_calls)
        with self.assertRaisesRegex(RuntimeError, "parking mesh has foreign users"):
            cap.close()
        self.assertEqual(len(deletion_calls), before)
        self.assertIn(foreign.pointer, objects)
        self.assertFalse(cap._closed)

    def test_receipt_write_failure_preserves_primary_ownership_error(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        source = cap.clones["body"]
        mesh = cap._mesh((1,), source, [Material(1)])
        Object(mesh)
        cap._cleanup_receipt = lambda report: (_ for _ in ()).throw(OSError("receipt write denied"))
        with self.assertRaises(BaseExceptionGroup) as caught:
            cap._release_meshes()
        self.assertIn("external users", str(caught.exception.exceptions[0]))
        self.assertIn("receipt write denied", str(caught.exception.exceptions[1]))
        self.assertNotIn(mesh.pointer, removed)

    def test_foreign_collection_membership_refuses_close_before_any_delete(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        cap._ensure_slots(1)
        foreign = Object(Mesh())
        cap._slots[0]["collection"].objects.link(foreign)
        before = len(deletion_calls)
        with self.assertRaisesRegex(RuntimeError, "collection has foreign owners"):
            cap.close()
        self.assertEqual(len(deletion_calls), before)
        self.assertIn(foreign.pointer, objects)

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

    def test_repeated_pool_staging_skips_unchanged_binding_writes(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        entries = list(cap.entry_views)
        cap._stage_pool([entries[0]])
        ob = slot["objects"][0]
        mesh, users = ob.data, ob.data.users
        before = (mesh.uvs.copy(), mesh.normals.copy(), mesh.materials.copy(), slot["keys"].copy())
        events = []
        with binding_writes(ob, events):
            cap._stage_pool([entries[0]])
            cap._stage_pool([entries[7]])
        self.assertEqual(events, [])
        self.assertIs(ob.data, mesh)
        self.assertEqual(mesh.users, users)
        self.assertEqual((mesh.uvs, mesh.normals, mesh.materials, slot["keys"]), before)
        self.assertEqual(ob.material_slots[0].link, "DATA")

    def test_repeated_pool_staging_compares_native_id_not_python_wrapper(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        entry = next(iter(cap.entry_views))
        cap._stage_pool([entry])
        ob, events = slot["objects"][0], []
        mesh = ob.data
        with binding_writes(ob, events, fresh_rna_wrapper=True):
            self.assertIsNot(ob.data, mesh)
            self.assertIsNot(ob.data, ob.data)
            cap._stage_pool([entry])
        self.assertEqual(events, [])
        self.assertIs(ob.data, mesh)

    def test_pool_staging_repairs_actual_mesh_despite_unchanged_cached_key(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        entry = next(iter(cap.entry_views))
        cap._stage_pool([entry])
        ob, expected = slot["objects"][0], slot["objects"][0].data
        keys = slot["keys"].copy()
        cap._park(ob)
        events = []
        with binding_writes(ob, events):
            cap._stage_pool([entry])
        self.assertEqual(slot["keys"], keys)
        self.assertEqual(events, [("data", expected.as_pointer()), ("link", "DATA")])
        self.assertIs(ob.data, expected)
        self.assertEqual((expected.users, cap._parking.users), (1, 0))

    def test_pool_staging_repairs_actual_object_link_without_mesh_reassignment(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        entry = next(iter(cap.entry_views))
        cap._stage_pool([entry])
        ob, expected = slot["objects"][0], slot["objects"][0].data
        ob.material_slots[0].link = "OBJECT"
        events = []
        with binding_writes(ob, events):
            cap._stage_pool([entry])
        self.assertEqual(events, [("link", "DATA")])
        self.assertIs(ob.data, expected)
        self.assertEqual(ob.material_slots[0].link, "DATA")

    def test_changed_palette_still_parks_rebinds_and_preserves_source(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        slot = real_slot(cap)
        entries = list(cap.entry_views)
        cap.tile_material = lambda entry, material: (Material(1 if entry == entries[0] else 2), None)
        cap._stage_pool([entries[0]])
        ob, old_mesh = slot["objects"][0], slot["objects"][0].data
        source, source_users = cap.sources["body"].data, cap.sources["body"].data.users
        events = []
        with binding_writes(ob, events):
            cap._stage_pool([entries[1]])
        self.assertEqual(events, [("link", "OBJECT"), ("link", "DATA"),
                                 ("link", "OBJECT"), ("link", "DATA"),
                                 ("data", cap._parking.as_pointer()),
                                 ("data", ob.data.as_pointer()), ("link", "DATA")])
        self.assertNotEqual(ob.data.as_pointer(), old_mesh.as_pointer())
        self.assertIn((old_mesh.as_pointer(), 0), deletion_calls)
        self.assertEqual(ob.data.materials[0].as_pointer(), 2)
        self.assertIs(cap.sources["body"].data, source)
        self.assertEqual(source.users, source_users)
        self.assertEqual((ob.data.uvs, ob.data.normals), (source.uvs, source.normals))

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
            cap._slots[0]["pieces"] = {piece.key: piece for piece in
                cap.render_catalog.pieces("horse_Bay", entry)}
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
            cap.s.as_pointer = lambda: 101
            cap.s.view_layers = [NS(as_pointer=lambda: 102, update=lambda: None)]
            context = NS(scene=NS(as_pointer=lambda: 201),
                view_layer=NS(as_pointer=lambda: 202, update=lambda: None))
            @contextmanager
            def override(**values):
                original = context.scene, context.view_layer
                context.scene, context.view_layer = values["scene"], values["view_layer"]
                try: yield
                finally: context.scene, context.view_layer = original
            context.temp_override = override
            runtime = NS(context=context, ops=NS(render=NS(render=render)))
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
            direct_calls=[]
            cap.render_backend=NS(engine_id="OWNED_DIRECT",validate=lambda arm: direct_calls.append(("validate",arm)),
                render=lambda arm,extent:(direct_calls.append(("render",arm,extent)) or (values,{})))
            cap.s.render.engine="OWNED_DIRECT"
            cap.reader=NS(read_native=lambda *args: self.fail("Direct arm used file transport"))
            runtime.ops.render.render=lambda: self.fail("Direct arm used stock bpy operator")
            with patch.object(pool,"bpy",runtime):
                direct,direct_report=cap._render_arm(plan,boxes,"pbr2x",{entry:0})
                cap.s.render.engine="CYCLES"
                with self.assertRaisesRegex(RuntimeError,"bounds violated"):
                    cap._render_arm(plan,boxes,"pbr2x",{entry:0})
            for key in ("rgba","depth","team"):
                np.testing.assert_array_equal(direct[entry][key],result[entry][key])
            self.assertEqual(direct[entry]["origin"],result[entry]["origin"])
            self.assertEqual(sum(c[0]=="render" for c in direct_calls),1)
            self.assertEqual(direct_report["transport"],"direct")
            self.assertTrue(direct_report["render_includes_field_readback"])

            # A native call may finish successfully with no coverage in this
            # tile. Refuse it before dispatch to an anonymous encoder thread.
            rgba.fill(0)
            weight.fill(0)
            values.aid.fill(0)
            values.team.fill(0)
            cap.s.render.engine = "OWNED_DIRECT"
            with patch.object(pool, "bpy", runtime):
                with self.assertRaisesRegex(RuntimeError, "Empty native pbr2x component: frame 96, " + entry):
                    cap._render_arm(plan, boxes, "pbr2x", {entry:0})


class DormantParkingTests(unittest.TestCase):
    def fixture(self):
        cap=capture(selected=["horse_Bay"],max_contexts=1)
        materials=[Material(101),Material(102)]
        cap.sources["body"].data.materials=materials.copy()
        cap.base_cases["horse_Bay"]["slots"]["body"]=materials.copy()
        cap.snapshot(96);slot=real_slot(cap);entry=next(iter(cap.entry_views))
        cap._stage_pool([entry])
        return cap,slot["objects"][0],entry

    def test_late_inactive_object_materials_are_cleared_without_mesh_or_source_changes(self):
        cap,obj,entry=self.fixture()
        cap._park(obj);cap._stage_pool([entry])  # A late override must not trust an earlier park.
        mesh=obj.data;materials=list(mesh.materials);source=list(cap.sources["body"].data.materials)
        hidden=[Material(201),Material(202)]
        with dormant_object_materials(obj,hidden) as state:
            cap._park(obj)
            self.assertEqual(state.hidden,[None,None])
            self.assertEqual(state.links,["DATA","DATA"])
            self.assertIs(obj.data,cap._parking)
            self.assertEqual(mesh.materials,materials)
            self.assertEqual(cap.sources["body"].data.materials,source)
        cap.close()

    def test_material_link_and_data_setter_failures_restore_owned_object_state(self):
        for failure in ("clear_material","restore_link","data_before","data_after"):
            with self.subTest(failure=failure):
                cap,obj,entry=self.fixture();obj.hide_render=False
                mesh=obj.data;materials=list(mesh.materials);hidden=[Material(201),Material(202)]
                with dormant_object_materials(obj,hidden,failure=failure) as state:
                    with self.assertRaisesRegex(RuntimeError,"injected "+failure):cap._park(obj)
                    self.assertIs(obj.data,mesh)
                    self.assertEqual(state.hidden,hidden)
                    self.assertEqual(state.links,["DATA","DATA"])
                    self.assertFalse(obj.hide_render)
                    self.assertEqual(mesh.materials,materials)
                cap.close()

    def test_unowned_object_refusal_does_not_expose_or_clear_its_slots(self):
        cap,obj,entry=self.fixture();source=cap.clones["body"]
        hidden=[Material(201),Material(202)]
        with dormant_object_materials(source,hidden) as state:
            with self.assertRaisesRegex(RuntimeError,"unowned pool object"):cap._park(source)
            self.assertEqual(state.hidden,hidden)
            self.assertEqual(state.events,[])
        cap.close()

    def test_hidden_slot_capture_failures_restore_original_links_before_any_clear(self):
        for failure in ("capture_restore_before","capture_material_get"):
            with self.subTest(failure=failure):
                cap,obj,entry=self.fixture();obj.hide_render=False
                mesh=obj.data;materials=list(mesh.materials);hidden=[Material(201),Material(202)]
                with dormant_object_materials(obj,hidden,failure=failure) as state:
                    with self.assertRaisesRegex(RuntimeError,"injected "+failure):cap._park(obj)
                    self.assertIs(obj.data,mesh)
                    self.assertEqual(state.hidden,hidden)
                    self.assertEqual(state.links,["DATA","DATA"])
                    self.assertFalse(obj.hide_render)
                    self.assertFalse(any(event[0]=="material" for event in state.events))
                    self.assertEqual(mesh.materials,materials)
                cap.close()

    def test_ignored_data_rollback_is_reported_without_writing_hidden_refs_to_wrong_mesh(self):
        cap,obj,entry=self.fixture();mesh=obj.data;materials=list(mesh.materials)
        hidden=[Material(201),Material(202)]
        with dormant_object_materials(obj,hidden,failure="rollback_data_ignored") as state:
            with self.assertRaises(BaseExceptionGroup) as caught:cap._park(obj)
            self.assertIn("injected data_after",str(caught.exception.exceptions[0]))
            self.assertTrue(any("Original pool mesh was not restored" in str(error)
                                for error in caught.exception.exceptions[1:]))
            self.assertIs(obj.data,cap._parking)
            self.assertEqual(state.hidden,[None,None])
            self.assertEqual(mesh.materials,materials)
        obj.data=mesh  # Remove only this test's ignored-setter injection before owned cleanup.
        cap.close()


class CatalogPoolTests(unittest.TestCase):
    def test_default_catalog_is_lazy_and_preserves_capture_tables(self):
        cap = capture(selected=["core_lamellar_steel", "horse_Bay"], max_contexts=1)
        calls = []
        cap.tile_material = lambda entry, material: (calls.append(entry) or material, None)
        tables = {key: (id(getattr(cap, key)), copy.deepcopy(getattr(cap, key)))
                  for key in ("cases", "base_cases")}
        cap.snapshot(96)
        self.assertEqual(calls, [])
        real_slot(cap)
        entry = "horse_Bay__face_0"
        cap._stage_pool([entry])
        self.assertEqual(calls, [entry])
        self.assertEqual(set(cap._slots[0]["pieces"]), {"body"})
        for key, (identity, table) in tables.items():
            self.assertEqual(id(getattr(cap, key)), identity)
            self.assertEqual(getattr(cap, key).keys(), table.keys())
            self.assertEqual({k: tuple(sorted(v["objects"])) for k,v in getattr(cap, key).items()},
                             {k: tuple(sorted(v["objects"])) for k,v in table.items()})
        cap.close()

    def test_catalog_release_follows_pool_parking_before_next_snapshot(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96); slot = real_slot(cap)
        cap._stage_pool([next(iter(cap.entry_views))])
        native_release = cap.render_catalog.release_pose
        observed = []
        def release():
            observed.append((not cap.tile_geometry, slot["objects"][0].data is cap._parking,
                             bool(cap.clones), cap.phase))
            return native_release()
        cap.render_catalog.release_pose = release
        cap.snapshot(97)
        self.assertEqual(observed, [(True, True, True, 96)])
        self.assertEqual(cap.render_catalog.phase, 97)
        cap.close()

    def test_catalog_close_failure_is_not_reported_as_pool_complete(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96)
        native_close = cap.render_catalog.close
        cap.render_catalog.close = lambda: dict(complete=False, remaining_owned_ids=1)
        with self.assertRaisesRegex(RuntimeError, "catalog did not establish"):
            cap.close()
        self.assertFalse(cap._closed)
        cap.render_catalog.close = native_close
        self.assertTrue(cap.close()["complete"])

    def test_catalog_close_runs_after_parking_before_persistent_pool_id_deletion(self):
        cap = capture(selected=["horse_Bay"], max_contexts=1)
        cap.snapshot(96); slot = real_slot(cap)
        cap._stage_pool([next(iter(cap.entry_views))])
        close = cap.render_catalog.close
        observed = []
        def catalog_close():
            observed.append((not cap.tile_geometry, slot["objects"][0].data is cap._parking,
                             slot["objects"][0].as_pointer() in objects,
                             slot["collection"].as_pointer() in collections))
            return close()
        cap.render_catalog.close = catalog_close
        cap.close()
        self.assertEqual(observed, [(True, True, True, True)])


if __name__ == "__main__":
    unittest.main()
