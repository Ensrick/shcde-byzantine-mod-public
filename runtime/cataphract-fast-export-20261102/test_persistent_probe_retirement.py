"""Fixture bookkeeping with actual OwnedIDs and controlled Main; no native proof."""
import copy
import json
from types import SimpleNamespace as NS
import unittest

from join_probe import OwnedIDs
from test_join_probe import ClientMain
import persistent_join_probe as probe

KINDS=("objects","meshes","materials","collections","lights","node_groups","images","cameras","worlds","scenes","actions")


def identity(item):
    return dict(pointer=item.as_pointer(),name=item.name,python_type=type(item).__name__,session_uid=None)


def fixture():
    main=ClientMain()
    for kind in KINDS:
        if not hasattr(main.bpy.data,kind):setattr(main.bpy.data,kind,[])
    owner=OwnedIDs(main.bpy)
    control=owner.add("materials",main.new("materials",name="unrelated live owned source control"))
    mesh=owner.add("meshes",main.new("meshes"))
    obj=owner.add("objects",main.new("objects",data=mesh))
    expected=dict(objects=(identity(obj),),meshes=(identity(mesh),))
    registered={kind:frozenset(rows) for kind,rows in owner.owned.items()}
    # The actual existing controlled Main remove methods account for native
    # Object.data and Mesh.material references. Owner.add registrations remain.
    main.bpy.data.objects.remove(obj,do_unlink=True)
    main.bpy.data.meshes.remove(mesh,do_unlink=False)
    current={kind:{item.as_pointer():item.users for item in getattr(main.bpy.data,kind)} for kind in KINDS}
    return NS(main=main,owner=owner,control=control,expected=expected,current=current,registered=registered)


class Tests(unittest.TestCase):
    def test_exact_absent_registration_retirement_preserves_unrelated_owner_and_primitive_receipt(self):
        value=fixture();old=copy.deepcopy(value.owner.owned)
        self.assertEqual(sum(map(len,old.values())),3)
        receipt=probe.retire_snapshot_ids(value.owner,value.expected,value.current,registered_before=value.registered)
        self.assertEqual(value.owner.owned["objects"],set())
        self.assertEqual(value.owner.owned["meshes"],set())
        self.assertEqual(value.owner.owned["materials"],{value.control.as_pointer()})
        self.assertEqual(receipt,dict(objects=1,meshes=1,native_absence_verified=True,
            identities=json.loads(json.dumps(value.expected))))
        self.assertEqual(json.loads(json.dumps(receipt,allow_nan=False))["identities"]["objects"][0]["pointer"],
            value.expected["objects"][0]["pointer"])
        self.assertEqual(len(value.main.bpy.data.materials),1)

    def test_old_stale_registration_rejects_recycled_client_but_exact_retirement_allows_it(self):
        for retire in (False,True):
            with self.subTest(retire=retire):
                value=fixture();reused=value.expected["meshes"][0]["pointer"]
                if retire:probe.retire_snapshot_ids(value.owner,value.expected,value.current,registered_before=value.registered)
                client=value.main.new("meshes");client.pointer=reused
                if retire:
                    admitted=value.owner._clients({"meshes":(client,)})
                    self.assertIs(admitted["meshes"][reused],client)
                else:
                    with self.assertRaisesRegex(RuntimeError,"Unknown, aliased, stale or externally pinned client ID"):
                        value.owner._clients({"meshes":(client,)})

    def test_live_same_kind_and_recycled_cross_kind_ids_refuse_before_any_registration_mutation(self):
        for kind in ("objects","meshes","materials","scenes","missing_kind","extra_kind","malformed_kind"):
            with self.subTest(kind=kind):
                value=fixture();before=copy.deepcopy(value.owner.owned)
                pointer=value.expected["objects"][0]["pointer"]
                if kind=="missing_kind":value.current.pop("scenes")
                elif kind=="extra_kind":value.current["unknown_native_kind"]={}
                elif kind=="malformed_kind":value.current["scenes"]=[]
                else:value.current[kind][pointer]=0
                with self.assertRaises((RuntimeError,ValueError)):
                    probe.retire_snapshot_ids(value.owner,value.expected,value.current,registered_before=value.registered)
                self.assertEqual(value.owner.owned,before)

    def test_unknown_repeated_and_cross_kind_expected_pointers_refuse_before_any_mutation(self):
        for mode in ("unknown","repeated","cross_kind","keys","unrelated_registry"):
            with self.subTest(mode=mode):
                value=fixture();before=copy.deepcopy(value.owner.owned);expected=copy.deepcopy(value.expected)
                if mode=="unknown":expected["objects"][0]["pointer"]=999999
                elif mode=="repeated":expected["objects"]*=2
                elif mode=="cross_kind":expected["meshes"][0]["pointer"]=expected["objects"][0]["pointer"]
                elif mode=="keys":expected["materials"]=()
                else:
                    value.owner.owned["materials"].add(999999)
                    before=copy.deepcopy(value.owner.owned)
                with self.assertRaises((RuntimeError,ValueError)):
                    probe.retire_snapshot_ids(value.owner,expected,value.current,registered_before=value.registered)
                self.assertEqual(value.owner.owned,before)

    def test_nonprimitive_and_malformed_expected_identity_refuse_without_registry_changes(self):
        for mode in ("boolean_pointer","negative_pointer","missing_field","native_reference","not_tuple"):
            with self.subTest(mode=mode):
                value=fixture();before=copy.deepcopy(value.owner.owned);expected=copy.deepcopy(value.expected)
                row=expected["objects"][0]
                if mode=="boolean_pointer":row["pointer"]=True
                elif mode=="negative_pointer":row["pointer"]=-1
                elif mode=="missing_field":row.pop("python_type")
                elif mode=="native_reference":row["name"]=value.control
                else:expected["objects"]=list(expected["objects"])
                with self.assertRaises((RuntimeError,ValueError)):
                    probe.retire_snapshot_ids(value.owner,expected,value.current,registered_before=value.registered)
                self.assertEqual(value.owner.owned,before)


if __name__=="__main__":unittest.main()
