"""Explicit fake native user-map boundaries; no actual Blender ownership proof."""
from types import SimpleNamespace as NS
import unittest

import actor_material_diagnostics as subject


class ID:
    def __init__(self,key,name,**fields):
        self.key,self.name=key,name;self.session_uid=key;self.__dict__.update(fields)
    def as_pointer(self):return self.key


def fixture():
    data_material=ID(1,"original-data",users=2,use_fake_user=True)
    effective=ID(2,"effective-case",users=1,use_fake_user=False)
    mesh=ID(3,"source-mesh",materials=[data_material])
    obj=ID(4,"source-object",data=mesh,material_slots=[NS(link="OBJECT",material=effective)])
    clone_mesh=ID(5,"current-snapshot-mesh",materials=[data_material])
    clone=ID(6,"current-snapshot-object",data=clone_mesh)
    arena=NS(source_materials=(effective,),ids=NS(owned={"objects":set(),"meshes":set(),"materials":set(),"collections":set()}))
    cap=NS(sources={"source":obj},clones={},cases={"base":dict(slots={"source":[effective]})},render_catalog=NS(arena=arena))
    users={data_material:{mesh},effective:{obj}}
    def user_map(*,subset):
        assert subset=={data_material,effective}
        return {material:set(owners) for material,owners in users.items()}
    return cap,NS(data=NS(user_map=user_map)),data_material,effective,clone,users


class Tests(unittest.TestCase):
    def test_explicit_source_data_and_effective_case_domains_with_native_incoming_owners(self):
        cap,bpy,data,effective,clone,users=fixture()
        before=subject.material_state(cap,bpy)
        cap.clones={"source":clone};users[data].add(clone.data);data.users+=1
        after=subject.material_state(cap,bpy);proof=subject.changed_materials(before,after)
        self.assertEqual(proof["changed"],1)
        row=proof["rows"][0]
        self.assertEqual((row["pointer"],row["users_before"],row["users_after"]),(1,2,3))
        self.assertTrue(row["use_fake_user"]);self.assertFalse(row["registered_source_material"])
        self.assertEqual(row["provenance"],[["source_data","source",0]])
        self.assertEqual(row["incoming_added"][0]["roles"],[["snapshot_mesh","source"]])
        self.assertFalse(row["incoming_added"][0]["arena_owned"])
        self.assertFalse(proof["ownership_policy_changed"])
        self.assertEqual(before["materials"][0]["users"],2)
        self.assertEqual(len(before["materials"][0]["incoming"]),1)
        self.assertTrue(after["materials"][1]["registered_source_material"])
        self.assertIn(["case","base","source",0],after["materials"][1]["provenance"])

    def test_native_maps_cannot_introduce_unqualified_target_material(self):
        cap,bpy,*_=fixture()
        foreign=ID(100,"unrelated-material",users=1,use_fake_user=True)
        bpy.data.user_map=lambda **kwargs:{foreign:set()}
        with self.assertRaisesRegex(RuntimeError,"Unexpected material diagnostic"):
            subject.material_state(cap,bpy)

    def test_every_diagnostic_dimension_is_bounded_and_no_native_state_is_written(self):
        cap,bpy,data,effective,clone,users=fixture()
        for options in (dict(maximum_ids=1),dict(maximum_references=1),dict(maximum_bytes=1)):
            with self.subTest(options=options),self.assertRaisesRegex(RuntimeError,"bound exceeded"):
                subject.material_state(cap,bpy,**options)
        self.assertEqual((data.users,data.use_fake_user,effective.users),(2,True,1))
        self.assertEqual(cap.clones,{})

    def test_identity_or_scope_changes_refuse_instead_of_hiding_a_borrower(self):
        cap,bpy,*_=fixture();before=subject.material_state(cap,bpy)
        after=subject.material_state(cap,bpy);after["materials"][0]["use_fake_user"]=False
        with self.assertRaisesRegex(RuntimeError,"identity/provenance changed"):
            subject.changed_materials(before,after)
        after=subject.material_state(cap,bpy);after["materials"].pop()
        with self.assertRaisesRegex(RuntimeError,"identity domain changed"):
            subject.changed_materials(before,after)


if __name__=="__main__":unittest.main()
