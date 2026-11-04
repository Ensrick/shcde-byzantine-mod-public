"""Source protocol/ownership dispatch controls; no Blender geometry emulation."""
from types import SimpleNamespace as NS
import unittest

import catalogue_pool as subject


class ID:
    counter = 10
    def __init__(self, **values):
        ID.counter += 1; self.p = ID.counter; self.__dict__.update(values)
    def as_pointer(self): return self.p


def fixture(*, resident=False):
    events = []
    mat = ID()
    sources = {"logical_"+str(i): ID(data=ID()) for i in range(170)}
    clones = {name: ID(data=ob.data) for name, ob in sources.items()}
    keys = tuple("case_"+str(i) for i in range(74))
    bindings = {key: tuple(NS(logical_name=name, prototype=clones[name], materials=(mat,), camera_visible=j == 0)
        for j, name in enumerate(list(sources)[:2])) for key in keys}
    data = NS(objects=list(sources.values())+list(clones.values()), meshes=[ob.data for ob in sources.values()],
        lights=[], collections=[], images=[])
    class Pool:
        def __init__(self, *a, **k): raise AssertionError("Original actor constructor forbidden")
        def _own(self, kind, item): self._owned[kind][item.as_pointer()] = item; return item
        def stats(self): return dict(marker="original_stats")
        def _stage_pool(self, entries): events.append(("original_stage", entries)); return "staged"
        def _release_meshes(self, next_phase=None): events.append(("original_release", next_phase))
        def close(self):
            for kind, rows in self._owned.items():
                getattr(data, kind)[:] = [item for item in getattr(data, kind) if item.as_pointer() not in rows]
                rows.clear()
            self._closed = True
            return dict(complete=True, remaining_owned_ids=0)
        def verify(self): return super().verify()
    class Resident:
        def _stage_pool(self, entries): events.append("resident_policy"); return super()._stage_pool(entries)
        def _release_meshes(self, next_phase=None): events.append("resident_release"); return super()._release_meshes(next_phase)
    class Snapshot:
        phase = source_frame = 96
        working_threads = 1
        color_case_order = keys
        case_bindings = bindings
        prototypes = {}
        coordinate_by_copy = {123: "opaque_shader_suffix"}
        cam = NS(cam=NS(data=NS(clip_end=60.)))
        def __init__(self): self.sources, self.clones = sources, clones; self.owned, self.retired = [], []
        def own(self, kind, item): self.owned.append((kind, item)); return item
        def retire_deleted(self, rows, receipt):
            self.retired.append((rows, receipt))
            assert receipt["complete"] and receipt["remaining_owned_ids"] == 0
            assert all(p not in {item.as_pointer() for item in getattr(data, kind)} for kind, values in rows.items() for p in values)
        def material(self, value):
            assert value is mat
            return mat
        def copy_material(self, value):
            assert value is mat
            made = ID(); self.owned.append(("materials", made)); events.append("owned_material_copy")
            return made
        def verify(self): return dict(complete=True, canonical_exact=True)
    snapshot = Snapshot()
    def tile_material(context, key, source):
        if source.as_pointer() in context.tile_mats: return context.tile_mats[source.as_pointer()]
        value = context.material(source).copy()
        events.append("authoritative_rewrite")
        context.tile_mats[source.as_pointer()] = (value, None)
        return value, None
    module = NS(_Pool=Pool, bpy=NS(data=data), NativeFieldReader=lambda *a, **k: NS(),
        TILED=NS(tile_material=tile_material))
    cls = subject.capture_class(resident=resident, pool_module=module, resident_mixin=Resident)
    cap = cls(snapshot, encoder=lambda *a: None, stage=lambda *a, **k: None)
    return cap, snapshot, module, mat, events


class CompactPoolTests(unittest.TestCase):
    def test_constructor_bypasses_original_actor_and_preserves_full_primary_masks(self):
        cap, snapshot, module, mat, events = fixture()
        self.assertEqual(len(cap.entry_views), 592)
        self.assertEqual(len(cap.base_cases), 74)
        self.assertEqual(cap.base_cases["case_0"]["groups"], dict(logical_0="primary", logical_1="occluder"))
        self.assertEqual(events, [])
        self.assertIs(cap.sources, snapshot.sources)
        self.assertEqual(cap.verify(), dict(complete=True, canonical_exact=True))

    def test_only_the_explicit_resident_policy_changes_inheritance(self):
        for resident in (False, True):
            cap, snapshot, module, mat, events = fixture(resident=resident)
            self.assertEqual(cap._stage_pool(["entry"]), "staged")
            self.assertEqual(events, (["resident_policy"] if resident else [])+[("original_stage", ["entry"])])

    def test_diagnostics_reports_actual_working_role_including_api_one_thread(self):
        cap, snapshot, module, mat, events = fixture()
        self.assertEqual(cap.diagnostics()["working_render_threads"], 1)
        snapshot.working_threads = 2
        self.assertEqual(cap.diagnostics()["working_render_threads"], 2)
        self.assertEqual(cap.diagnostics()["frozen_source_threads"], 1)

    def test_source_material_identity_stays_native_and_copy_is_owned_before_rewrite(self):
        cap, snapshot, module, mat, events = fixture()
        self.assertIs(cap.material(mat), mat)
        first = cap.tile_material("entry", mat)
        self.assertEqual(events, ["owned_material_copy", "authoritative_rewrite"])
        self.assertEqual(snapshot.owned, [("materials", first[0])])
        self.assertIs(cap.tile_material("other_entry", mat)[0], first[0])
        self.assertEqual(len(snapshot.owned), 1)

    def test_all_pool_allocations_join_shared_owner_and_retire_only_after_absence(self):
        cap, snapshot, module, mat, events = fixture()
        item = ID()
        module.bpy.data.objects.append(item)
        self.assertIs(cap._own("objects", item), item)
        self.assertEqual(snapshot.owned, [("objects", item)])
        cap._retire_absent(); self.assertEqual(snapshot.retired, [])
        module.bpy.data.objects.remove(item)
        cap._retire_absent()
        self.assertEqual(snapshot.retired[0][0]["objects"], {item.as_pointer(): item})
        self.assertEqual(cap._registered["objects"], {})

    def test_final_close_retires_exact_independently_removed_ids(self):
        cap, snapshot, module, mat, events = fixture(resident=True)
        item = ID(); module.bpy.data.meshes.append(item); cap._own("meshes", item)
        self.assertTrue(cap.close()["complete"])
        self.assertEqual(snapshot.retired[0][0]["meshes"], {item.as_pointer(): item})

    def test_primary_operation_and_retirement_errors_are_both_preserved(self):
        cap, snapshot, module, mat, events = fixture()
        def operation(): raise ValueError("original operation failure")
        def retirement(): raise RuntimeError("ownership retirement failure")
        cap._retire_absent = retirement
        with self.assertRaises(BaseExceptionGroup) as caught:
            cap._retiring_call(operation)
        self.assertEqual([str(error) for error in caught.exception.exceptions],
            ["original operation failure", "ownership retirement failure"])

    def test_same_pose_reuse_never_evaluates_or_deletes_canonical_source(self):
        cap, snapshot, module, mat, events = fixture()
        self.assertFalse(cap.snapshot(96)["source_evaluation_performed"])
        with self.assertRaisesRegex(RuntimeError, "sealed pose"): cap.snapshot(97)
        with self.assertRaisesRegex(RuntimeError, "CatalogueSnapshot"): cap._release_snapshots()
        with self.assertRaisesRegex(RuntimeError, "original actor controls unavailable"): cap.direct_reference()

    def test_render_pieces_use_exact_logical_name_material_and_primary_flags(self):
        cap, snapshot, module, mat, events = fixture()
        pieces = cap.render_catalog.pieces("case_0", "case_0__face_3")
        self.assertEqual([row.key for row in pieces], ["logical_0", "logical_1"])
        self.assertEqual([row.camera_visible for row in pieces], [True, False])
        self.assertIs(pieces[0].prototype, snapshot.clones["logical_0"])
        self.assertEqual(pieces[0].logical_assignments, (("logical_0", (mat.as_pointer(),)),))
        self.assertEqual(cap.render_catalog.borrowed_ids()["objects"], {ob.as_pointer() for ob in snapshot.sources.values()})

    def test_catalogue_catalog_cannot_cross_pose_or_reopen_after_close(self):
        cap, snapshot, module, mat, events = fixture()
        snapshot.phase = 97
        with self.assertRaisesRegex(RuntimeError, "pose boundary"): cap.render_catalog.pieces("case_0", "entry")
        cap.render_catalog.close()
        with self.assertRaisesRegex(RuntimeError, "current catalogue pose"): cap.render_catalog.prepare_pose()

    def test_invalid_policy_and_pool_bounds_refuse_before_actor_constructor(self):
        with self.assertRaises(RuntimeError): subject.capture_class(resident=1)
        cap, snapshot, module, mat, events = fixture()
        cls = type(cap)
        for options in (dict(max_contexts=0), dict(max_pixels=2**20+1), dict(tile_width=10), dict(verify_reuse=1)):
            with self.subTest(options=options), self.assertRaises(RuntimeError):
                cls(snapshot, encoder=lambda *a: None, stage=lambda *a, **k: None, **options)


if __name__ == "__main__": unittest.main()
