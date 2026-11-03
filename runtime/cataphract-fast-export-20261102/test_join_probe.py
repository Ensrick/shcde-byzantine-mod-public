"""Pure join-policy/comparator/ownership guards. Native operator is not emulated."""
import ast
import copy
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("join_probe_subject", HERE/"join_probe.py")
subject = importlib.util.module_from_spec(spec); spec.loader.exec_module(subject)


def records():
    rows = {str(i):dict(position=[float(i),0.,0.],normal=[0.,0.,1.],uv={"UVMap":[i/4,.5]},
        coordinate=[i/3,.2,.3],team=.5,piece=4,material=123) for i in range(3)}
    return dict(corners=rows,triangles=[["0","1","2"]])


def node(kind, output=None, **kwargs):
    return NS(type=kind,outputs=[] if output is None else [NS(name=output,is_linked=True,links=[])],**kwargs)


def policy_object(materials=()):
    flags = {name:(0 if name == "pass_index" else False if name in ("hide_render","is_holdout","is_shadow_catcher") else True)
             for name in subject.FLAGS}
    return NS(type="MESH",parent=None,constraints=[],modifiers=[],material_slots=[NS(link="DATA") for _ in materials],
        data=NS(materials=list(materials),attributes=[],uv_layers=[NS(name="UVMap",active_render=True)]),**flags)


class ID:
    count = 10
    def __init__(self,kind,**kwargs):
        ID.count += 1
        self.pointer,self.kind,self.users,self.use_fake_user = ID.count,kind,0,False
        self.name = "id"+str(self.pointer); self.__dict__.update(kwargs)
    def as_pointer(self): return self.pointer


class Links(list):
    def __contains__(self,value):
        return any(item.name == value for item in self) if isinstance(value,str) else super().__contains__(value)
    def unlink(self,item): self.remove(item); item.users -= 1


def runtime(*, after_remove=None):
    deleted = []
    class IDs(list):
        def remove(self,item,**kwargs):
            deleted.append((item.kind,item.pointer))
            if item.kind == "objects":
                if item.data: item.data.users -= 1
                for collection in item.users_collection: collection.objects.remove(item)
            if item.kind == "meshes":
                for material in item.materials: material.users -= 1
            super().remove(item)
            if after_remove is not None:after_remove(item)
    master = NS(children=Links())
    data = NS(**{kind:IDs() for kind in subject.KINDS},scenes=[NS(collection=master)])
    return NS(data=data,context=NS(scene=NS(collection=master))),deleted


def allocated(bpy,owner):
    collection = ID("collections",objects=Links(),children=Links()); collection.users = 1
    mesh = ID("meshes",materials=[])
    material = ID("materials"); mesh.materials.append(material); material.users = 1
    obj = ID("objects",data=mesh,users_collection=[collection]); obj.users = mesh.users = 1
    collection.objects.append(obj); bpy.context.scene.collection.children.append(collection)
    for kind,item in (("collections",collection),("objects",obj),("meshes",mesh),("materials",material)):
        getattr(bpy.data,kind).append(item); owner.add(kind,item)
    return obj,mesh,material,collection


class ClientMain:
    """Current Main collections and public incoming-user edges, not native RNA."""
    classes = {kind:type("Client_"+kind, (ID,), {}) for kind in (*subject.KINDS, "lights", "node_groups")}
    def __init__(self):
        self.hook, self.map_hook, self.map_calls = None, None, 0
        self.bpy,self.deleted = runtime(after_remove=self.removed)
        for kind in ("lights", "node_groups"):setattr(self.bpy.data, kind, type(self.bpy.data.meshes)())
        scene = ID("scenes", collection=self.bpy.context.scene.collection)
        self.bpy.data.scenes = [scene]
        self.bpy.data.user_map = self.user_map

    def new(self, kind, **fields):
        defaults = dict(objects=dict(data=None, users_collection=[]), meshes=dict(materials=[]),
                        collections=dict(objects=Links(), children=Links())).get(kind, {})
        item = self.classes[kind](kind, **(defaults | fields))
        getattr(self.bpy.data, kind).append(item)
        if kind == "objects" and item.data is not None:item.data.users += 1
        return item

    def removed(self, item):
        for group in getattr(item, "node_groups", ()):group.users -= 1
        if self.hook is not None:self.hook(item)

    def user_map(self, *, subset):
        self.map_calls += 1
        incoming = {item:set() for item in subset}
        def edge(target, owner):
            if target in incoming:incoming[target].add(owner)
        for obj in self.bpy.data.objects:
            edge(obj.data, obj)
            for collection in obj.users_collection:edge(obj, collection)
        for mesh in self.bpy.data.meshes:
            for material in mesh.materials:edge(material, mesh)
        for material in self.bpy.data.materials:
            for group in getattr(material, "node_groups", ()):edge(group, material)
        for scene in self.bpy.data.scenes:
            for collection in scene.collection.children:edge(collection, scene)
        for collection in self.bpy.data.collections:
            for child in collection.children:edge(child, collection)
        return self.map_hook(incoming, subset) if self.map_hook is not None else incoming


class ProtectedCleanupDiagnosticsTests(unittest.TestCase):
    def test_final_users_guard_reports_native_delta_without_changing_refusal(self):
        protected=None
        def mutate(item):
            if item.kind=="objects":protected.users=5
        bpy,deleted=runtime(after_remove=mutate)
        protected=ID("materials",users=2);bpy.data.materials.append(protected)
        owner=subject.OwnedIDs(bpy);allocated(bpy,owner)
        with self.assertRaisesRegex(RuntimeError,"^Join cleanup changed protected ID identities/users$") as caught:owner.close()
        details=caught.exception.diagnostic
        self.assertEqual(details["stage"],"protected_cleanup_final")
        self.assertEqual(details["excluded_registered_client_counts"],{})
        diff=details["kinds"]["materials"]
        self.assertEqual(diff["counts"],dict(missing=0,new=0,users_changed=1))
        row=diff["records"][0]
        self.assertEqual((row["expected_users"],row["current_users"]),(2,5))
        self.assertEqual(row["pointer"],protected.pointer)
        self.assertEqual(row["original"]["name"],protected.name)
        self.assertEqual(row["current"]["name"],protected.name)
        self.assertIs(row["pyWrapperMatch"],True)
        self.assertEqual([kind for kind,_ in deleted],["objects","meshes","materials","collections"])
        self.assertTrue(owner.owned["objects"])  # Existing failure state is retained.
        self.assertEqual(json.loads(json.dumps(details,allow_nan=False)),details)

    def test_final_missing_and_new_native_ids_are_distinguished(self):
        protected=replacement=None
        def mutate(item):
            nonlocal replacement
            if item.kind=="collections":
                bpy.data.materials.remove(protected)
                replacement=ID("materials");bpy.data.materials.append(replacement)
        bpy,_=runtime(after_remove=mutate)
        protected=ID("materials");bpy.data.materials.append(protected)
        owner=subject.OwnedIDs(bpy);allocated(bpy,owner)
        with self.assertRaisesRegex(RuntimeError,"^Join cleanup changed protected ID identities/users$") as caught:owner.close()
        diff=caught.exception.diagnostic["kinds"]["materials"]
        self.assertEqual(diff["counts"],dict(missing=1,new=1,users_changed=0))
        missing,new=diff["records"]
        self.assertEqual((missing["reason"],missing["pointer"]),("missing",protected.pointer))
        self.assertIsNone(missing["current"])
        self.assertEqual((new["reason"],new["pointer"]),("new",replacement.pointer))
        self.assertIsNone(new["original"])

    def test_context_is_bounded_primitive_and_survives_stale_identity_getters(self):
        bpy,_=runtime();items=[]
        for _ in range(500):
            item=ID("materials",name="material-"*100);bpy.data.materials.append(item);items.append(item)
        owner=subject.OwnedIDs(bpy)
        for item in items:item.users=1
        after={kind:{item.as_pointer():item.users for item in getattr(bpy.data,kind)} for kind in subject.KINDS}
        error=owner._protected_cleanup_failure(owner.before,after,{})
        diff=error.diagnostic["kinds"]["materials"]
        self.assertEqual(diff["counts"]["users_changed"],500)
        self.assertLessEqual(len(diff["records"]),8)
        self.assertIs(diff["records_truncated"],True)
        self.assertEqual(len(diff["records"][0]["current"]["name"]),128)
        self.assertLess(len(json.dumps(error.diagnostic,allow_nan=False)),65536)
        class Stale(ID):
            def __getattribute__(self,name):
                if name in ("name","use_fake_user","session_uid"):raise ReferenceError("Destroyed RNA")
                return object.__getattribute__(self,name)
        item=Stale("materials");bpy,_=runtime();bpy.data.materials.append(item)
        owner=subject.OwnedIDs(bpy);item.users=1
        after={kind:{v.as_pointer():v.users for v in getattr(bpy.data,kind)} for kind in subject.KINDS}
        row=owner._protected_cleanup_failure(owner.before,after,{}).diagnostic["kinds"]["materials"]["records"][0]
        self.assertEqual(row["current"]["name"],dict(error="ReferenceError"))
        self.assertEqual(json.loads(json.dumps(row,allow_nan=False)),row)

    def test_diagnostic_failure_never_replaces_original_exception(self):
        bpy,_=runtime();owner=subject.OwnedIDs(bpy)
        class Broken:
            def __iter__(self):raise ReferenceError("Injected diagnostic inventory failure")
        bpy.data.materials=Broken()
        error=owner._protected_cleanup_failure(owner.before,owner.before,{})
        self.assertEqual(str(error),"Join cleanup changed protected ID identities/users")
        self.assertEqual(error.diagnostic,dict(schema="cat-owned-protected-cleanup/1",stage="protected_cleanup_final",diagnostic_error="ReferenceError"))


class PreservedClientTests(unittest.TestCase):
    def test_admission_refusal_reports_live_owned_identity_without_relaxing_policy(self):
        main=ClientMain();owner=subject.OwnedIDs(main.bpy)
        obj,_,_,_=allocated(main.bpy,owner)
        obj.name="owned-client-"*30;obj.session_uid=404
        with self.assertRaisesRegex(RuntimeError, "^Unknown, aliased, stale or externally pinned client ID$") as caught:
            owner.close(preserved_ids=dict(objects=(obj,)))
        details=caught.exception.diagnostic
        self.assertEqual(details["stage"], "client_admission")
        self.assertEqual(details["kind"], "objects")
        self.assertEqual(details["pointer"], obj.pointer)
        self.assertEqual(details["pointer_type"], "int")
        self.assertIs(details["initial_registration"], False)
        self.assertIs(details["pyWrapperMatch"], True)
        self.assertIs(details["seenInRegistration"], False)
        self.assertEqual(details["pointerInOwnedKinds"], ["objects"])
        self.assertEqual(details["beforeKinds"], [])
        self.assertEqual(details["initialClientKinds"], [])
        for identity in (details["provided"], details["current"]):
            self.assertEqual(identity["name"], obj.name[:128])
            self.assertEqual(identity["python_type"], "ID")
            self.assertIs(identity["use_fake_user"], False)
            self.assertEqual(identity["session_uid"], 404)
        self.assertIn(obj.pointer, owner.owned["objects"])
        self.assertEqual(main.deleted, [])
        self.assertEqual(json.loads(json.dumps(details, allow_nan=False)), details)

    def test_admission_diagnostics_survive_stale_getters_and_nonfinite_pointer_context(self):
        def stale_get(self, name):
            if name in ("name", "use_fake_user", "session_uid") and object.__getattribute__(self, "__dict__").get("stale"):
                raise ReferenceError("Injected destroyed RNA wrapper")
            return object.__getattribute__(self, name)
        stale_type=type("Stale_"+"R"*160, (ID,), {"__getattribute__":stale_get})
        main=ClientMain();owner=subject.OwnedIDs(main.bpy)
        obj=stale_type("objects",data=None,users_collection=[])
        main.bpy.data.objects.append(obj);owner.add("objects",obj);obj.stale=True
        with self.assertRaisesRegex(RuntimeError, "^Unknown, aliased, stale or externally pinned client ID$") as caught:
            owner.close(preserved_ids=dict(objects=(obj,)))
        details=caught.exception.diagnostic
        self.assertIs(details["pyWrapperMatch"], True)
        for identity in (details["provided"],details["current"]):
            self.assertEqual(len(identity["python_type"]),96)
            for field in ("name", "use_fake_user", "session_uid"):
                self.assertEqual(identity[field],dict(error="ReferenceError"))
        self.assertEqual(main.deleted, [])
        self.assertLess(len(json.dumps(details,allow_nan=False)),4096)
        main=ClientMain();bad=main.new("materials");bad.pointer=float("nan")
        with self.assertRaisesRegex(RuntimeError, "^Unknown, aliased, stale or externally pinned client ID$") as caught:
            subject.OwnedIDs(main.bpy,preserved_ids=dict(materials=(bad,)))
        details=caught.exception.diagnostic
        self.assertEqual(details["pointer_type"], "float")
        self.assertEqual(details["pointer"],dict(type="float"))
        self.assertIs(details["initial_registration"], True)
        self.assertEqual(json.loads(json.dumps(details,allow_nan=False)),details)

    def test_registered_initial_parking_users_can_grow_and_late_ids_are_explicit(self):
        main = ClientMain();parking = main.new("meshes");slot = main.new("objects", data=parking)
        protected = main.new("materials")
        initial = dict(meshes=(parking,), objects=(slot,))
        owner = subject.OwnedIDs(main.bpy, preserved_ids=initial);allocated(main.bpy, owner)
        late_slot = main.new("objects", data=parking)
        material,light = main.new("materials"),main.new("lights")
        clients = dict(initial, objects=(slot, late_slot), materials=(material,), lights=(light,))
        self.assertEqual(parking.users, 2)
        report = owner.close(preserved_ids=clients)
        self.assertTrue(report["preserved_client_users_and_incoming_refs_unchanged"])
        self.assertEqual(report["preserved_client_ids"], dict(meshes=1, objects=2, materials=1, lights=1))
        self.assertEqual(parking.users, 2)
        self.assertEqual(main.user_map(subset={parking})[parking], {slot,late_slot})
        self.assertIn(protected, main.bpy.data.materials)
        self.assertEqual([kind for kind,_ in main.deleted], ["objects", "meshes", "materials", "collections"])
        self.assertEqual(owner._initial_clients, {})
        self.assertEqual(owner._original_ids, {})

    def test_late_only_client_material_and_empty_kind_tuple_are_supported(self):
        main = ClientMain();owner = subject.OwnedIDs(main.bpy);allocated(main.bpy,owner)
        material = main.new("materials")
        report = owner.close(preserved_ids=dict(materials=(material,), meshes=()))
        self.assertTrue(report["complete"])
        self.assertIn(material, main.bpy.data.materials)
        self.assertEqual(report["preserved_client_ids"], dict(materials=1, meshes=0))

    def test_default_remains_strict_and_does_not_call_user_map(self):
        main = ClientMain();owner = subject.OwnedIDs(main.bpy);allocated(main.bpy,owner)
        main.new("meshes")
        with self.assertRaisesRegex(RuntimeError, "Unexpected/missing"):owner.close()
        self.assertEqual(main.map_calls, 0)
        self.assertEqual(main.deleted, [])
        main = ClientMain();owner = subject.OwnedIDs(main.bpy);allocated(main.bpy,owner)
        self.assertTrue(owner.close()["complete"])
        self.assertEqual(main.map_calls, 0)

    def test_original_reclassification_initial_omission_owned_alias_and_kind_are_refused(self):
        for fault in ("original", "omitted", "owned", "wrong_kind", "duplicate", "fake_user"):
            main = ClientMain();material=main.new("materials")
            initial = dict(materials=(material,)) if fault == "omitted" else {}
            owner = subject.OwnedIDs(main.bpy, preserved_ids=initial)
            obj,mesh,owned_material,collection = allocated(main.bpy,owner)
            if fault == "duplicate":material=main.new("materials")  # Isolate duplicate rejection from original reclassification.
            clients = dict(materials=(material,))
            if fault == "omitted":clients = {}
            elif fault == "owned":clients = dict(materials=(owned_material,))
            elif fault == "wrong_kind":clients = dict(meshes=(material,))
            elif fault == "duplicate":clients = dict(materials=(material,material))
            elif fault == "fake_user":material.use_fake_user=True
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):owner.close(preserved_ids=clients)
            self.assertEqual(main.deleted, [])

    def test_invalid_registration_shapes_pointers_and_budget_refuse_before_native_user_map(self):
        for value in ([], dict(images=()), dict(materials=[])):
            main = ClientMain()
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                subject.OwnedIDs(main.bpy, preserved_ids=value)
            self.assertEqual(main.map_calls, 0)
        main = ClientMain();material=main.new("materials")
        with self.assertRaisesRegex(RuntimeError, "Bounded"):
            subject.OwnedIDs(main.bpy, preserved_ids=dict(materials=(material,)*8193))
        for value in (0, -1, True, 1.5):
            main = ClientMain();material = main.new("materials");material.pointer=value
            with self.subTest(pointer=value), self.assertRaises(RuntimeError):
                subject.OwnedIDs(main.bpy, preserved_ids=dict(materials=(material,)))
        main = ClientMain();stale=ID("materials")
        with self.assertRaises(RuntimeError):subject.OwnedIDs(main.bpy, preserved_ids=dict(materials=(stale,)))

    def test_missing_or_recycled_initial_and_protected_id_identity_refuse_before_delete(self):
        for client in (False, True):
            for fault in ("missing", "same_pointer_replacement", "changed_pointer"):
                main = ClientMain();material=main.new("materials")
                owner=subject.OwnedIDs(main.bpy, preserved_ids=dict(materials=(material,)) if client else {})
                allocated(main.bpy,owner)
                if fault == "changed_pointer":material.pointer += 100000
                else:
                    list.remove(main.bpy.data.materials, material)  # Simulate pre-existing external mutation, not owner cleanup.
                    if fault == "same_pointer_replacement":
                        replacement=main.new("materials");replacement.pointer=material.pointer
                with self.subTest(client=client, fault=fault), self.assertRaises(RuntimeError):owner.close()
                self.assertEqual(main.deleted, [])

    def test_unknown_light_node_group_and_protected_extra_changes_stay_strict_in_client_mode(self):
        for kind in ("lights", "node_groups"):
            for fault in ("new", "missing", "users"):
                main=ClientMain();original=main.new(kind)
                owner=subject.OwnedIDs(main.bpy, preserved_ids={});allocated(main.bpy,owner)
                if fault == "new":main.new(kind)
                elif fault == "missing":list.remove(getattr(main.bpy.data,kind),original)
                else:original.users += 1
                with self.subTest(kind=kind, fault=fault), self.assertRaises(RuntimeError):owner.close()
                if fault != "users":self.assertEqual(main.deleted, [])
        main=ClientMain();group=main.new("node_groups")
        with self.assertRaises(RuntimeError):subject.OwnedIDs(main.bpy, preserved_ids=dict(node_groups=(group,)))
        main=ClientMain();group=main.new("node_groups");group.users=1
        owner=subject.OwnedIDs(main.bpy,preserved_ids={});_,_,material,_=allocated(main.bpy,owner)
        material.node_groups=(group,);group.users+=1
        self.assertTrue(owner.close()["complete"])
        self.assertEqual(group.users, 1)  # Owned material's temporary group reference was released.

    def test_join_owned_incoming_reference_refuses_before_delete_and_can_retry_after_parking(self):
        main=ClientMain();client=main.new("materials")
        clients=dict(materials=(client,));owner=subject.OwnedIDs(main.bpy,preserved_ids=clients)
        _,mesh,material,_=allocated(main.bpy,owner)
        mesh.materials.append(client);client.users+=1
        with self.assertRaisesRegex(RuntimeError, "join-owned references"):owner.close()
        self.assertEqual(main.deleted, [])
        self.assertTrue(owner._initial_clients and owner._original_ids)
        mesh.materials.remove(client);client.users-=1
        self.assertTrue(owner.close()["complete"])
        self.assertEqual(owner._initial_clients, {})
        self.assertEqual(owner._original_ids, {})

    def test_client_users_incoming_or_identity_mutation_during_cleanup_fails_post_bookend(self):
        for fault in ("users", "incoming", "identity"):
            main=ClientMain();parking=main.new("meshes");a=main.new("objects",data=parking);b=main.new("objects")
            clients=dict(meshes=(parking,),objects=(a,b))
            owner=subject.OwnedIDs(main.bpy,preserved_ids=clients);allocated(main.bpy,owner)
            mutated=False
            def mutate(item):
                nonlocal mutated
                if mutated:return
                mutated=True
                if fault == "users":parking.users += 1
                elif fault == "incoming":a.data=None;b.data=parking  # Same final users, different actual owner.
                else:
                    list.remove(main.bpy.data.meshes,parking)
                    replacement=main.new("meshes");replacement.pointer=parking.pointer
            main.hook=mutate
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):owner.close()
            self.assertTrue(main.deleted)
            self.assertTrue(owner._initial_clients and owner._original_ids)


class Tests(unittest.TestCase):
    def test_budget_and_main_keep_native_import_after_start_and_source_gate(self):
        for bad in (True,0,-1,2*2**30+1,2.0):
            with self.assertRaises(RuntimeError): subject.validate_budget(bad)
        self.assertEqual(subject.validate_budget(2*2**30),2*2**30)
        tree = ast.parse((HERE/"join_probe.py").read_bytes())
        self.assertFalse(any(isinstance(n,ast.Import) and any(a.name in ("bpy","numpy","mathutils") for a in n.names) for n in tree.body))
        main = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == "main")
        native_line = next(n.lineno for n in main.body if isinstance(n,ast.Import) and n.names[0].name == "bpy")
        budget_line = next(n.lineno for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id == "validate_budget")
        self.assertLess(budget_line,native_line)

    def test_exact_corner_properties_and_explicit_position_normal_tolerances(self):
        original = records(); self.assertTrue(subject.compare(original,copy.deepcopy(original))["passed"])
        candidate = copy.deepcopy(original); candidate["corners"]["0"]["position"][0] += 3e-6
        report = subject.compare(original,candidate)
        self.assertTrue(report["passed"]); self.assertFalse(report["world_position_and_normal_bits_exact"])
        candidate["corners"]["0"]["position"][0] += 2e-6
        self.assertFalse(subject.compare(original,candidate)["passed"])
        for field in ("uv","coordinate","team","piece","material"):
            candidate = copy.deepcopy(original); candidate["corners"]["0"][field] = "different"
            self.assertFalse(subject.compare(original,candidate)["passed"])

    def test_normal_reversal_winding_nonfinite_and_missing_corners_are_never_hidden(self):
        original = records(); reversed_normal = copy.deepcopy(original)
        reversed_normal["corners"]["0"]["normal"] = [0.,0.,-1.]
        result = subject.compare(original,reversed_normal)
        self.assertFalse(result["passed"] or result["normal_sign_preserved"])
        for kind in ("winding","missing","nonfinite"):
            candidate = copy.deepcopy(original)
            if kind == "winding": candidate["triangles"][0].reverse()
            if kind == "missing": candidate["corners"].pop("0")
            if kind == "nonfinite": candidate["corners"]["0"]["normal"][0] = float("nan")
            with self.assertRaises(RuntimeError): subject.compare(original,candidate)
        with self.assertRaises(ValueError): subject.compare(original,original,position_atol=float("inf"))

    def test_signed_zero_bit_changes_are_reported_and_uv_exactness_is_strict(self):
        original = records(); candidate = copy.deepcopy(original)
        candidate["corners"]["0"]["position"][1] = -0.0
        self.assertFalse(subject.compare(original,candidate)["world_position_and_normal_bits_exact"])
        candidate = copy.deepcopy(original); candidate["corners"]["0"]["uv"]["UVMap"][0] = -0.0
        self.assertFalse(subject.compare(original,candidate)["uv_generic_attributes_and_face_material_identity_exact"])

    def test_rigid_control_never_launders_failed_nonuniform_contract_or_bookends(self):
        cases = {label:dict(supported=label != "nonuniform",native_operator_finished=True) for label in subject.CASES}
        result = subject.case_summary(cases,True)
        self.assertTrue(result["rigid_control_supported"] and result["native_operator_supported"])
        self.assertTrue(result["positive_controls_supported"] and result["rigid_rotation_supported"]
                        and result["positive_uniform_scale_supported"])
        self.assertFalse(result["native_api_supported"] or result["nonuniform_supported"])
        cases["nonuniform"]["supported"] = True
        self.assertTrue(subject.case_summary(cases,True)["native_api_supported"])
        self.assertFalse(subject.case_summary(cases,False)["native_api_supported"])
        self.assertFalse(subject.case_summary({"rigid_control":cases["rigid_control"]},True)["native_api_supported"])
        self.assertFalse(subject.case_summary(cases,False)["positive_controls_supported"])
        cases.pop("rigid_rotation")
        self.assertFalse(subject.case_summary(cases,True)["positive_controls_supported"])

    def test_explicit_rigid_rotation_and_positive_uniform_matrices_keep_negative_original(self):
        import numpy as np
        class Matrix:
            @staticmethod
            def Translation(values):
                result = np.eye(4); result[:3,3] = values; return result
            @staticmethod
            def Rotation(angle,dimensions,axis):
                self.assertEqual(dimensions,4)
                c,s = np.cos(angle),np.sin(angle)
                result = np.eye(4)
                if axis == "Z": result[:3,:3] = [[c,-s,0],[s,c,0],[0,0,1]]
                elif axis == "Y": result[:3,:3] = [[c,0,s],[0,1,0],[-s,0,c]]
                else: self.fail("Unexpected rotation axis")
                return result
            @staticmethod
            def Diagonal(values): return np.diag(values)
        translation = subject.control_matrix(Matrix,"rigid_control")
        rotation = subject.control_matrix(Matrix,"rigid_rotation")
        uniform = subject.control_matrix(Matrix,"positive_uniform_scale")
        np.testing.assert_array_equal(translation[:3,:3],np.eye(3))
        self.assertFalse(np.array_equal(rotation[:3,:3],np.eye(3)))
        np.testing.assert_allclose(rotation[:3,:3].T@rotation[:3,:3],np.eye(3),atol=1e-15)
        np.testing.assert_allclose(np.linalg.svd(uniform[:3,:3],compute_uv=False),[1.75]*3,atol=1e-15)
        np.testing.assert_allclose(uniform[:3,:3]/1.75,rotation[:3,:3],atol=1e-15)
        self.assertGreater(np.linalg.det(rotation[:3,:3]),0)
        self.assertGreater(np.linalg.det(uniform[:3,:3]),0)
        self.assertIsNone(subject.control_matrix(Matrix,"nonuniform"))
        with self.assertRaises(ValueError): subject.control_matrix(Matrix,"unknown")

    def test_coordinate_geometry_instancer_and_reserved_attribute_policy_rejects(self):
        for n in (node("TEX_COORD","Generated"),node("TEX_COORD","Object"),node("NEW_GEOMETRY","Position"),
                  node("OBJECT_INFO","Random"),node("GROUP"),node("SCRIPT"),node("TEX_NOISE"),
                  node("AMBIENT_OCCLUSION"),node("BEVEL"),
                  node("ATTRIBUTE","Vector",attribute_type="OBJECT",attribute_name="foo"),
                  node("ATTRIBUTE","Vector",attribute_type="GEOMETRY",attribute_name="position"),
                  node("UVMAP","UV",from_instancer=True)):
            material = NS(use_nodes=True,node_tree=NS(nodes=[n]))
            self.assertTrue(subject.material_rejections(material),n.type)
        for n in (node("TEX_COORD","UV"),node("ATTRIBUTE","Vector",attribute_type="GEOMETRY",attribute_name="CAT_Native_Coord_0")):
            self.assertFalse(subject.material_rejections(NS(use_nodes=True,node_tree=NS(nodes=[n]))))
        n = node("BSDF_PRINCIPLED",inputs=[NS(name="Subsurface Weight",is_linked=False,default_value=.1)])
        self.assertTrue(subject.material_rejections(NS(use_nodes=True,node_tree=NS(nodes=[n]))))

    def test_only_reserved_depth_object_index_is_eligible(self):
        socket = NS(name="Object Index",is_linked=True,links=[])
        target = NS(type="MATH",name="CAT_Tile_Depth_Offset",operation="SUBTRACT",inputs=[object(),object()])
        socket.links.append(NS(to_node=target,to_socket=target.inputs[1]))
        material = NS(use_nodes=True,node_tree=NS(nodes=[NS(type="OBJECT_INFO",outputs=[socket])]))
        self.assertFalse(subject.material_rejections(material))
        target.operation = "ADD"; self.assertTrue(subject.material_rejections(material))

    def test_object_flags_uvs_attribute_schema_and_object_material_links_require_split(self):
        a,b = policy_object(),policy_object()
        self.assertFalse(subject.join_rejections([a,b]))
        b.visible_shadow = False; self.assertTrue(subject.join_rejections([a,b])); b.visible_shadow = True
        a.data.attributes = [NS(name="field",data_type="FLOAT",domain="POINT")]
        b.data.attributes = [NS(name="field",data_type="INT",domain="FACE")]
        self.assertTrue(subject.join_rejections([a,b]))
        b.data.attributes = []; b.data.uv_layers[0].name = "OtherUV"
        self.assertTrue(subject.join_rejections([a,b]))
        b.data.uv_layers[0].name = "UVMap"; b.material_slots = [NS(link="OBJECT")]
        self.assertTrue(subject.join_rejections([a,b]))

    def test_whole_owned_cleanup_orders_dependencies_and_is_idempotent(self):
        bpy,deleted = runtime(); owner = subject.OwnedIDs(bpy); allocated(bpy,owner)
        report = owner.close()
        self.assertEqual([kind for kind,_ in deleted],["objects","meshes","materials","collections"])
        self.assertEqual(report["remaining_owned_ids"],0)
        owner.close(); self.assertEqual(len(deleted),4)

    def test_foreign_mesh_material_and_unknown_id_refuse_before_any_delete(self):
        for kind in ("mesh","material","unknown"):
            bpy,deleted = runtime()
            foreign = ID("objects",data=None,users_collection=[]); bpy.data.objects.append(foreign)
            foreign_mesh = ID("meshes",materials=[]); bpy.data.meshes.append(foreign_mesh)
            owner = subject.OwnedIDs(bpy); obj,mesh,material,collection = allocated(bpy,owner)
            if kind == "mesh": foreign.data = mesh; mesh.users += 1
            if kind == "material": foreign_mesh.materials.append(material); material.users += 1
            if kind == "unknown": bpy.data.meshes.append(ID("meshes",materials=[]))
            with self.assertRaises(RuntimeError): owner.close()
            self.assertEqual(deleted,[])

    def test_allocation_alias_and_extra_nonobject_mesh_user_are_refused(self):
        bpy,deleted = runtime(); original = ID("meshes",materials=[]); bpy.data.meshes.append(original)
        owner = subject.OwnedIDs(bpy)
        with self.assertRaises(RuntimeError): owner.add("meshes",original)
        obj,mesh,material,collection = allocated(bpy,owner); mesh.users += 1
        with self.assertRaises(RuntimeError): owner.close()
        self.assertEqual(deleted,[])


if __name__ == "__main__": unittest.main(verbosity=2)
