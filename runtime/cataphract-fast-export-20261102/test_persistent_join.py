"""Arena orchestration with explicit fake RNA boundaries; not native proof."""
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import persistent_join as subject


class ID:
    def __init__(self,pointer,**values):self.pointer=pointer;self.__dict__.update(values)
    def as_pointer(self):return self.pointer


class Registry:
    def __init__(self,bpy,*,preserved_ids):
        self.initial=preserved_ids;self.closed=[]
        self.owned={kind:set() for kind in ("objects","meshes","materials","collections")}
    def close(self,*,preserved_ids):
        self.closed.append(preserved_ids)
        for values in self.owned.values():values.clear()
        return dict(complete=True,remaining_owned_ids=0)


def capture():
    material=ID(1)
    case=dict(role="core",objects={"a","b"},groups=dict(a="core",b="horse"),slots=dict(a=[material],b=[material]))
    return NS(phase=None,clones={},base_cases={"core":case},render_keys=("core",),matrices={},invalid=False,
        tile_geometry={},_slots=[],_parking=None)


def snapshots(cap,phase):
    cap.phase=phase
    cap.clones={name:ID(phase*10+i,data=ID(phase*10+i+100),matrix_world=np.eye(4)) for i,name in enumerate(("a","b"))}
    cap.matrices={name:np.eye(4) for name in cap.clones}


class Recipe:
    def __init__(self):self.refreshes=[]
    def validate_sources(self,pose):
        if pose.cap.invalid:raise RuntimeError("Source topology changed; recompile required")
    def refresh(self,pose):self.refreshes.append(pose.cap.phase)


class Builder:
    instances=[]
    def __init__(self,cap,*,render_keys,bpy,allow_hue,owner,recipe_sink):
        self.cap,self.owner,self.sink=cap,owner,recipe_sink;self.semantic={}
        prototype=ID(30,data=ID(31,users=1),hide_render=False)
        self.render_descriptors={"joined":NS(prototype=prototype,facing_anchor="a",logical_assignments=(("a",(1,)),("b",(1,))))}
        self.case_descriptors={"core":("joined",)};self.build_calls=0
        owner.owned["objects"].add(30);owner.owned["meshes"].add(31)
        self.instances.append(self)
    def build(self):
        self.build_calls+=1;self.sink(self.render_descriptors,{"a":0,"b":1})
        return dict(complete=True,native_geometry_verified=True,geometry_not_duplicated=True,render_calls=0,source_frame=self.cap.phase)


def compiled(arena,records,ordinals):
    arena.ordinals=dict(ordinals);arena.recipes={key:Recipe() for key in records};arena.bytes=64


class Tests(unittest.TestCase):
    def setUp(self):Builder.instances=[]

    def test_field_refusal_keeps_bounded_exact_bit_diagnostics(self):
        expected=np.zeros((10000,3),np.float32);actual=expected.copy()
        actual[1,2]=-0.;actual[9000,1]=.125
        with self.assertRaises(subject.PersistentFieldMismatch) as caught:
            subject.require_array("normal",actual,expected)
        proof=caught.exception.diagnostic
        self.assertEqual(proof["changed_elements"],2)
        self.assertEqual(proof["maximum_abs_error"],.125)
        self.assertLessEqual(len(proof["examples"]),8)
        self.assertEqual(proof["examples"][0]["index"],5)
        self.assertEqual(expected[9000,1],0)

    def test_fresh_ray_state_is_part_of_the_prewrite_source_contract(self):
        recipe=subject.PieceRecipe.__new__(subject.PieceRecipe)
        recipe.members={0:"source"};recipe.layout=NS(source_topology_keys={0:"proven"})
        recipe.source_schema={0:"same"};recipe.source_ray={0:"cold"}
        pose=NS(rows={0:dict(schema="same",ray="cold")},topology_matches=lambda *args:True)
        recipe.validate_sources(pose)
        pose.rows[0]["ray"]="changed"
        with self.assertRaisesRegex(RuntimeError,"Source ray/Cycles/instance"):recipe.validate_sources(pose)

    def test_snapshot_evaluation_state_is_checked_before_reading_geometry(self):
        for field,value in (("type","CURVE"),("parent",object()),("constraints",[object()]),("modifiers",[object()])):
            clone=NS(type="MESH",parent=None,constraints=[],modifiers=[])
            setattr(clone,field,value)
            with self.subTest(field=field),self.assertRaisesRegex(RuntimeError,"evaluated unparented unconstrained Mesh"):
                subject.PoseFields.validate_clone(clone,"source")

    def test_baked_coordinates_are_fresh_per_pose_and_cached_only_within_pose(self):
        inverse=np.eye(4);inverse[0,3]=.375
        cap=NS(points={"source":np.array([[.125,.25,.5]],np.float64)},
            coordinate_matrices={7:NS(inverted=lambda:inverse)})
        def pose():
            result=subject.PoseFields.__new__(subject.PoseFields)
            result.cap=cap;result.bytes=0;result.maximum_bytes=1024;result.coordinate_cache={}
            return result
        first=pose();expected=np.array([[.5,.25,.5]],np.float32)
        self.assertTrue(subject.same_bytes(first.coordinate("source",7),expected))
        self.assertIs(first.coordinate("source",7),first.coordinate("source",7))
        cap.points["source"][0,1]=.75
        second=pose();expected[0,1]=.75
        self.assertTrue(subject.same_bytes(second.coordinate("source",7),expected))
        self.assertFalse(subject.same_bytes(first.coordinate("source",7),expected))

    def test_owner_is_created_before_any_snapshot_and_registers_only_exact_source_materials(self):
        cap=capture()
        with patch.object(subject,"OwnedIDs",Registry):arena=subject.PersistentJoinArena(cap,bpy=object(),constructor=Builder)
        self.assertEqual(arena.ids.initial,{"materials":(cap.base_cases["core"]["slots"]["a"][0],)})
        snapshots(cap,96)
        with patch.object(subject,"OwnedIDs") as owner:
            with self.assertRaisesRegex(RuntimeError,"precede the first snapshot"):
                subject.PersistentJoinArena(cap,bpy=object(),constructor=Builder)
            owner.assert_not_called()

    def test_cold_once_then_fresh_pose_refresh_and_original_pose_recovery(self):
        cap=capture()
        with patch.object(subject,"OwnedIDs",Registry),patch.object(subject.PersistentJoinArena,"_compile",compiled), \
                patch.object(subject,"PoseFields",lambda cap,ordinals,**kwargs:NS(cap=cap)):
            arena=subject.PersistentJoinArena(cap,bpy=object(),constructor=Builder)
            receipts=[];prototype=None
            for phase in (96,97,96):
                snapshots(cap,phase);lease=arena.lease(cap,preserved_ids={})
                receipts.append(lease.build())
                current=lease.render_descriptors["joined"].prototype
                if prototype is not None:self.assertIs(current,prototype)
                prototype=current
                result=lease.close(preserved_ids={})
                self.assertEqual(result["remaining_owned_ids"],0)
                self.assertEqual(result["persistent_arena_retained_ids"],2)
            self.assertEqual(len(Builder.instances),1)
            self.assertEqual(Builder.instances[0].build_calls,1)
            self.assertEqual(arena.recipes["joined"].refreshes,[97,96])
            self.assertEqual([row["persistent_mode"] for row in receipts],["cold-native-join","warm-native-mesh-refresh","warm-native-mesh-refresh"])
            clients=dict(objects=(),meshes=(),materials=(),lights=(),collections=())
            final_clones=tuple(cap.clones.values())
            self.assertTrue(arena.close(clients)["complete"])
            self.assertEqual(arena.ids.closed[0]["objects"],final_clones)
            self.assertEqual(arena.ids.closed[0]["meshes"],tuple(obj.data for obj in final_clones))
            self.assertTrue(arena.closed)

    def test_structure_and_member_frame_invalidations_precede_any_refresh(self):
        for invalid in ("topology","frame","case"):
            with self.subTest(invalid=invalid),patch.object(subject,"OwnedIDs",Registry), \
                    patch.object(subject.PersistentJoinArena,"_compile",compiled), \
                    patch.object(subject,"PoseFields",lambda cap,ordinals,**kwargs:NS(cap=cap)):
                cap=capture();arena=subject.PersistentJoinArena(cap,bpy=object(),constructor=Builder)
                snapshots(cap,96);arena.prepare(96);arena.release(96)
                snapshots(cap,97)
                if invalid=="topology":cap.invalid=True
                elif invalid=="frame":cap.matrices["b"][0,3]=.1
                else:cap.base_cases["core"]["role"]="horse"
                with self.assertRaisesRegex(RuntimeError,"recompile required"):arena.prepare(97)
                self.assertEqual(arena.recipes["joined"].refreshes,[])
                self.assertIsNone(arena.active_phase)

    def test_pool_must_park_before_lease_and_arena_cleanup(self):
        cap=capture()
        with patch.object(subject,"OwnedIDs",Registry),patch.object(subject.PersistentJoinArena,"_compile",compiled):
            arena=subject.PersistentJoinArena(cap,bpy=object(),constructor=Builder)
            snapshots(cap,96);arena.prepare(96)
            with self.assertRaisesRegex(RuntimeError,"park before final"):arena.close({})
            arena.records["joined"].prototype.data.users=2
            with self.assertRaisesRegex(RuntimeError,"remains borrowed"):arena.release(96)
            self.assertEqual(arena.active_phase,96)

    def test_complete_mesh_copies_must_be_deleted_and_slot_data_parked(self):
        cap=capture()
        with patch.object(subject,"OwnedIDs",Registry),patch.object(subject.PersistentJoinArena,"_compile",compiled):
            arena=subject.PersistentJoinArena(cap,bpy=object(),constructor=Builder)
            snapshots(cap,96);arena.prepare(96)
            # A complete pool Mesh.copy has no effect on prototype.data.users.
            self.assertEqual(arena.records["joined"].prototype.data.users,1)
            cap.tile_geometry["copy"]=object()
            with self.assertRaisesRegex(RuntimeError,"cached pool geometry"):arena.release(96)
            cap.tile_geometry.clear();cap._parking=ID(300)
            slot=ID(301,data=ID(302),hide_render=True);cap._slots=[dict(objects=[slot])]
            with self.assertRaisesRegex(RuntimeError,"not parked"):arena.release(96)
            slot.data=cap._parking;slot.hide_render=False
            with self.assertRaisesRegex(RuntimeError,"not parked"):arena.release(96)
            slot.hide_render=True;arena.release(96)
            self.assertIsNone(arena.active_phase)


if __name__=="__main__":unittest.main()
