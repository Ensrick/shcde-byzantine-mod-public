"""Actual pool methods with fake IDs; not native geometry or renderer proof."""
import copy
from dataclasses import dataclass
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import test_hybrid_batch as base
from joined_render_catalog import JoinedRenderCatalog, ObjectRenderState, capture_layout


@dataclass(frozen=True)
class Descriptor:
    key: str
    prototype: object
    facing_anchor: str
    logical_assignments: tuple
    already_baked_coords_and_materials: bool = True


class Owner:
    def __init__(self, cap, *, bad=None):
        self.cap, self.bad = cap, bad
        self.render_descriptors, self.case_descriptors = {}, {}
        self.prototype = None
        self.close_observations = []

    def build(self):
        mesh = self.cap.clones["hidden_a"].data.copy()
        mesh.attributes = []
        obj = base.Object(mesh)
        obj.modifiers = []
        obj.visible_shadow = False
        self.prototype = obj
        if self.bad == "restored_frame": obj.matrix_world[0,0] += float(np.finfo(np.float32).eps)
        if self.bad == "nonfinite_frame": obj.matrix_world[0,0] = float("nan")
        if self.bad == "member_frame": self.cap.clones["hidden_b"].matrix_world[0,3] += .1
        if self.bad == "snapshot_frame": self.cap.matrices["hidden_b"][0,3] += .1
        assignments = tuple((name, (101,)) for name in ("hidden_a", "hidden_b"))
        if self.bad == "coverage": assignments = assignments[:1]
        record = Descriptor("cohort_0", obj, "hidden_a", assignments)
        self.render_descriptors = {record.key:record}
        self.case_descriptors = {key:(record.key,) for key in self.cap.render_keys}
        return dict(complete=True, native_geometry_verified=True, geometry_not_duplicated=True,
                    render_calls=0, source_frame=self.cap.phase)

    def close(self, *, preserved_ids=None):
        self.close_observations.append((len(self.cap.tile_geometry), len(self.cap._slots)))
        if self.prototype is not None:
            mesh = self.prototype.data
            if mesh.users != 1: raise RuntimeError("Prototype still borrowed by render objects")
            base.batch_remove(ids=(self.prototype,)); base.remove_mesh(mesh)
            self.prototype = None
        return dict(complete=True, remaining_owned_ids=0)


def fixture(*, bad=None):
    cap = base.capture(selected=["core_scale_steel", "horse_Bay"], max_contexts=1)
    for name in ("hidden_a", "hidden_b"):
        cap.sources[name] = base.Object(base.Mesh())
    for case in cap.base_cases.values():
        case["objects"].update(("hidden_a", "hidden_b"))
        case["groups"].update(hidden_a="core", hidden_b="core")
        case["slots"].update(hidden_a=[base.Material(101)], hidden_b=[base.Material(101)])
    cap._max_objects = 3; cap._mesh_limit = 3
    cap.snapshot(96)
    cap.render_catalog.close()
    owner = Owner(cap, bad=bad)
    catalog = JoinedRenderCatalog(cap, owner_factory=lambda _, **kwargs:owner)
    cap.render_catalog = catalog
    for obj in cap.clones.values(): obj.modifiers = []
    return cap, catalog, owner


class JoinedTests(unittest.TestCase):
    def setUp(self):
        self.patchers = [patch.object(base.Object, name, value, create=True) for name,value in
            (("visible_shadow", True), ("visible_diffuse", True), ("visible_camera", True),
             ("modifiers", []))]
        self.patchers.append(patch.object(base.Mesh, "attributes", [], create=True))
        for p in self.patchers: p.start()

    def tearDown(self):
        for p in reversed(self.patchers): p.stop()

    def test_real_stage_reduces_pieces_preserves_sources_and_prepared_hidden_material(self):
        cap, catalog, owner = fixture()
        before = capture_layout(cap)
        catalog.prepare_pose()
        self.assertEqual(capture_layout(cap), before)
        self.assertTrue(owner.prototype.hide_render)
        calls = []
        cap.tile_material = lambda entry, material: (calls.append(entry) or material, None)
        slot = base.real_slot(cap)
        cap._stage_pool(["horse_Bay__face_0"])
        self.assertEqual(len(slot["objects"]), 2)
        self.assertEqual(calls, ["horse_Bay__face_0"])
        pieces = slot["pieces"]
        self.assertEqual(tuple(pieces), ("body", "@occluder:cohort_0"))
        for name,obj in cap.tiles[0].items():
            cap._assign(obj, pieces[name], np.eye(4))
        self.assertTrue(cap.tiles[0]["body"].visible_shadow)
        self.assertFalse(cap.tiles[0]["@occluder:cohort_0"].visible_shadow)
        self.assertTrue(catalog.report()["pool_integrated"])
        self.assertEqual(capture_layout(cap), before)
        self.assertTrue(cap.close()["complete"])
        self.assertEqual(owner.close_observations, [(0, 1)])

    def test_failed_build_preserves_prototypes_until_caller_cleanup(self):
        for bad, message in (("coverage", "every hidden source"),
                ("member_frame", "original member"), ("snapshot_frame", "original member"),
                ("nonfinite_frame", "Finite exact4x4")):
            with self.subTest(bad=bad):
                cap, catalog, owner = fixture(bad=bad)
                before = capture_layout(cap)
                with self.assertRaisesRegex(RuntimeError, message): catalog.prepare_pose()
                self.assertIsNotNone(owner.prototype)
                self.assertEqual(capture_layout(cap), before)
                self.assertTrue(cap.close()["complete"])
                self.assertIsNone(owner.prototype)

    def test_unused_restored_prototype_frame_does_not_replace_original_render_frame(self):
        cap,catalog,owner=fixture(bad="restored_frame")
        before=capture_layout(cap)
        catalog.prepare_pose()
        evidence=catalog.report()["frame_validation"]
        self.assertEqual(evidence["validated_descriptors"],1)
        self.assertGreater(evidence["largest_prototype_anchor_delta"],0)
        slot=base.real_slot(cap);cap._stage_pool(["horse_Bay__face_0"])
        piece=slot["pieces"]["@occluder:cohort_0"]
        target=np.eye(4);target[1,3]=.37
        cap._assign(slot["objects"][1],piece,target)
        self.assertTrue(np.array_equal(slot["objects"][1].matrix_world,target))
        self.assertEqual(capture_layout(cap),before)
        cap.close()

    def test_refusal_retains_primitive_matrix_context_through_cleanup(self):
        cap,catalog,owner=fixture(bad="member_frame")
        with self.assertRaisesRegex(RuntimeError,"original member"):catalog.prepare_pose()
        before=copy.deepcopy(catalog.report()["frame_validation"])
        self.assertEqual(before["refused"]["member"],"hidden_b")
        self.assertEqual(before["refused"]["anchor"],"hidden_a")
        self.assertEqual(before["refused"]["prototype_anchor_max_abs_delta"],0)
        self.assertAlmostEqual(before["refused"]["member_anchor_current_max_abs_delta"],.1)
        json_value=__import__("json").dumps(before,allow_nan=False)
        cap.close()
        self.assertEqual(catalog.report()["frame_validation"],before)
        self.assertIn('"prototype_matrix"',json_value)

    def test_borrowed_prototypes_are_protected_from_pool_ownership(self):
        cap, catalog, owner = fixture(); catalog.prepare_pose()
        self.assertIn(owner.prototype.data.as_pointer(), cap._protected_geometry())
        with self.assertRaisesRegex(RuntimeError, "not a new owned ID"):
            cap._own("objects", owner.prototype)
        with self.assertRaisesRegex(RuntimeError, "not a new owned ID"):
            cap._own("meshes", owner.prototype.data)
        cap.close()

    def test_pool_close_retains_primitive_owner_preservation_receipt(self):
        cap,catalog,owner=fixture();catalog.prepare_pose()
        close=owner.close
        def observed_close(**kwargs):
            result=close(**kwargs)
            result["preserved_client_users_and_incoming_refs_unchanged"]=True
            return result
        owner.close=observed_close
        result=cap.close()
        self.assertTrue(result["render_catalog"]["owner_cleanup"]["preserved_client_users_and_incoming_refs_unchanged"])

    def test_new_pose_closes_catalog_after_parking_before_original_snapshot_replacement(self):
        cap, catalog, owner = fixture(); catalog.prepare_pose(); slot = base.real_slot(cap)
        cap._stage_pool(["horse_Bay__face_0"])
        cap.snapshot(97)
        self.assertEqual(owner.close_observations, [(0, 1)])
        self.assertEqual(catalog.phase, 97)
        self.assertTrue(all(obj.data is cap._parking for obj in slot["objects"]))
        cap.close()

    def test_hybrid_arm_refuses_before_staging(self):
        cap, catalog, owner = fixture(); catalog.prepare_pose()
        with self.assertRaisesRegex(ValueError, "restricted to PBR2x"):
            cap.stream_views(lambda *a:None, mode="hybrid1x")
        self.assertEqual(cap._slots, [])
        cap.close()

    def test_render_state_restores_reused_instance_values_without_source_mutation(self):
        source = NS(visible_shadow=False, color=(.1,.2,.3,1), lightgroup="original",
            light_linking=NS(receiver_collection=None, blocker_collection=None),
            cycles=NS(bl_rna=NS(properties=[NS(identifier="use_camera_cull",is_readonly=False,
                type="BOOLEAN",is_array=False)]),use_camera_cull=True))
        before = copy.deepcopy(vars(source))
        state = ObjectRenderState(source)
        target = NS(visible_shadow=True,color=(1,1,1,1),lightgroup="wrong",cycles=NS(use_camera_cull=False))
        state.apply(target)
        self.assertEqual((target.visible_shadow,target.color,target.lightgroup,target.cycles.use_camera_cull),
                         (False,(.1,.2,.3,1),"original",True))
        self.assertEqual(vars(source), before)
        source.light_linking.receiver_collection = object()
        with self.assertRaisesRegex(RuntimeError, "light-link overrides"): ObjectRenderState(source)


if __name__ == "__main__": unittest.main()
