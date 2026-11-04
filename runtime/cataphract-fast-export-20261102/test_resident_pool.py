"""Pure protocol/foreign-owner controls; native residency/pixels are separate gates."""
import ast
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec=importlib.util.spec_from_file_location("resident_guard_subject",os.environ.get("RESIDENT_GUARD_SUBJECT",str(HERE/"resident_pool.py")))
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)


def item(ptr, **fields):
    return NS(as_pointer=lambda: ptr, **fields)


class Native:
    def __init__(self, ptr=10, kind="MESH", data=None):
        self.__dict__.update(_ptr=ptr, type=kind, name="fixture", data=data or item(20, energy=100.),
            hide_render=False, writes=[], parent=None, constraints=[], modifiers=[], library=None,
            use_fake_user=False, use_extra_user=False, users=1, users_collection=(),
            material_slots=[NS(link="DATA",material=item(50))], matrix_world=((1.,0.,0.,0.),(0.,1.,0.,0.),(0.,0.,1.,5.),(0.,0.,0.,1.)),
            **{n: True for n in subject.VISIBILITY})

    def as_pointer(self): return self._ptr

    def __setattr__(self, name, value):
        self.writes.append((name, value))
        object.__setattr__(self, name, value)


class SliceCounter(list):
    def __init__(self,values=()):super().__init__(values);self.slices=0
    def __getitem__(self,key):
        if isinstance(key,slice):self.slices+=1
        return super().__getitem__(key)


class MembershipIndexTests(unittest.TestCase):
    @staticmethod
    def original_getter(data,ob):
        # Verbatim body of installed/official bpy_types.Object.users_collection
        # for Blender4.4.0. It is an independent tiny API reference, not a pool.
        return (tuple(collection for collection in data.collections if ob in collection.objects[:])
            + tuple(scene.collection for scene in data.scenes if ob in scene.collection.objects[:]))

    def test_exact_getter_order_duplicates_direct_ids_and_all_container_kinds(self):
        a,b=Native(10),Native(11)
        # Orphaned, linked, hidden and same-name containers still contribute.
        main=[item(30,name="same",objects=[a,a],library=item(90),hide_viewport=True),
            item(31,name="same",objects=[b,a],children=[],orphaned=True)]
        master=item(32,objects=[a,b])
        data=NS(collections=main,scenes=[NS(collection=master),NS(collection=main[0])])
        actual=subject.fresh_collection_memberships(data,{10,11,12})
        self.assertEqual(actual[10],self.original_getter(data,a))
        self.assertEqual(actual[11],self.original_getter(data,b));self.assertEqual(actual[12],())
        self.assertEqual(actual[10],(main[0],main[1],master,main[0]))

    def test_never_uses_recursive_parent_or_viewlayer_membership(self):
        ob=Native(10);child=item(30,objects=[ob]);parent=item(31,objects=[],children=[child],all_objects=[ob])
        master=item(32,objects=[],all_objects=[ob],children=[parent])
        data=NS(collections=[parent,child],scenes=[NS(collection=master,objects=[ob],view_layers=[NS(objects=[ob])])])
        self.assertEqual(subject.fresh_collection_memberships(data,{10})[10],(child,))

    def test_container_slices_are_one_per_call_independent_of_target_count(self):
        targets=[Native(i+10) for i in range(100)]
        collections=[item(i+1000,objects=SliceCounter(targets[i::4])) for i in range(4)]
        root=item(2000,objects=SliceCounter(targets))
        data=NS(collections=collections,scenes=[NS(collection=root)])
        actual=subject.fresh_collection_memberships(data,{o.as_pointer() for o in targets})
        self.assertEqual(len(actual),100)
        self.assertEqual([c.objects.slices for c in [*collections,root]],[1]*5)
        # The actual old getter body repeats the same container slices per Object.
        for ob in targets:self.assertEqual(actual[ob.as_pointer()],self.original_getter(data,ob))
        self.assertEqual([c.objects.slices for c in [*collections,root]],[101]*5)

    def test_every_call_observes_added_and_removed_memberships_without_cache(self):
        ob=Native(10);first=item(30,objects=[ob]);foreign=item(31,objects=[])
        data=NS(collections=[first,foreign],scenes=[])
        before=subject.fresh_collection_memberships(data,{10})
        first.objects=[];foreign.objects.append(ob)
        after=subject.fresh_collection_memberships(data,{10})
        self.assertEqual(before[10],(first,));self.assertEqual(after[10],(foreign,))


class HandleTests(unittest.TestCase):
    def test_native_hide_never_written_and_hidden_camera_change_does_not_activate(self):
        ob = Native()
        handle = subject.ResidentObjectHandle(ob)
        self.assertTrue(handle.hide_render)
        self.assertFalse(any(getattr(ob, n) for n in subject.VISIBILITY))
        handle.visible_camera = True
        self.assertTrue(handle.visible_camera)
        self.assertFalse(ob.visible_camera)
        handle.hide_render = False
        self.assertTrue(all(getattr(ob, n) for n in subject.VISIBILITY))
        handle.visible_camera = False
        self.assertFalse(ob.visible_camera)
        handle.hide_render = True
        handle.hide_render = False
        self.assertFalse(ob.visible_camera)
        self.assertTrue(all(getattr(ob, n) for n in subject.VISIBILITY if n != "visible_camera"))
        self.assertFalse(any(n == "hide_render" for n, _ in ob.writes))

    def test_real_legacy_scalar_helper_observes_logical_desired_state(self):
        source = ast.parse((HERE/"view_batch.py").read_text(encoding="utf8"))
        node = next(n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "set_changed_scalar")
        namespace = {}
        exec(compile(ast.Module(body=[node], type_ignores=[]), "actual_legacy_scalar", "exec"), namespace)
        set_scalar = namespace["set_changed_scalar"]
        ob = Native()
        handle = subject.ResidentObjectHandle(ob)
        set_scalar(handle, "visible_camera", False)
        self.assertFalse(handle.visible_camera)
        self.assertFalse(ob.visible_camera)
        set_scalar(handle, "hide_render", False)
        self.assertFalse(ob.visible_camera)
        self.assertTrue(ob.visible_diffuse)
        set_scalar(handle, "pass_index", 100)
        self.assertEqual(ob.pass_index, 100)

    def test_immutable_data_and_relationships_and_foreign_native_hide_refused(self):
        ob = Native()
        handle = subject.ResidentObjectHandle(ob)
        before = list(ob.writes)
        handle.data = ob.data
        self.assertEqual(ob.writes, before)
        for name, value in (("data", item(99)), ("parent", item(80)), ("material_slots", []), ("hide_render", 1)):
            with self.subTest(name=name), self.assertRaises(RuntimeError): setattr(handle, name, value)
        ob.hide_render = True
        with self.assertRaisesRegex(RuntimeError, "outside"): handle.hide_render = True

    def test_source_secondary_flags_are_restored_without_invention(self):
        ob = Native()
        desired = {n: n not in ("visible_camera", "visible_shadow") for n in subject.VISIBILITY}
        handle = subject.ResidentObjectHandle(ob, desired=desired)
        handle.hide_render = False
        self.assertEqual({n:getattr(ob, n) for n in subject.VISIBILITY}, desired)

    def test_light_protocol_restores_exact_energy_and_never_native_hides(self):
        ob = Native(kind="LIGHT")
        handle = subject.ResidentLightHandle(ob)
        self.assertEqual(ob.data.energy, 0.)
        self.assertTrue(handle.hide_render)
        handle.hide_render = False
        self.assertEqual(ob.data.energy, 100.)
        handle.hide_render = True
        self.assertEqual(ob.data.energy, 0.)
        self.assertFalse(any(n == "hide_render" for n, _ in ob.writes))
        with self.assertRaises(RuntimeError): handle.data = item(33)
        with self.assertRaises(RuntimeError): handle.hide_render = 0

    def test_pointer_and_native_properties_forward_without_owner_substitution(self):
        ob = Native()
        handle = subject.ResidentObjectHandle(ob)
        self.assertEqual(subject.pointer(handle), subject.pointer(ob))
        self.assertEqual(handle.material_slots[0].link, ob.material_slots[0].link)
        self.assertIs(handle.data, ob.data)
        self.assertEqual(handle.matrix_world, ob.matrix_world)
        with self.assertRaises(AttributeError): handle.material_slots[0].link = "OBJECT"
        with self.assertRaises(RuntimeError): handle.name = "structural rename"
        self.assertIsInstance(handle.constraints,tuple)
        self.assertIsInstance(handle.modifiers,tuple)


class ReferenceDiagnosticTests(unittest.TestCase):
    def weak_scene_case(self):
        scene=Native(70,kind="SCENE")
        collection=Native(30,kind="COLLECTION")
        scene.collection=Native(31,kind="COLLECTION")
        ob=Native(10,data=item(20))
        ob.users_collection=(collection,)
        scene.objects=[ob]
        scene.view_layers=[NS(objects=[ob])]
        cap=NS(resident_registry=NS(owners={10:dict(kind="registry_instance",slot=0,mesh=20)}),
            _owned=dict(objects={10:ob}),_slots=[dict(collection=collection)])
        users={ob:{collection,scene}}
        counted={30:dict(parent_references=1,light_link_references=4,parents=[dict(pointer=31)])}
        return cap,scene,collection,ob,users,counted

    def test_actual_failure_shape_is_RED_old_predicate_GREEN_precise_weak_scene_proof(self):
        import resident_pool_probe as probe
        cap,scene,collection,ob,users,counted=self.weak_scene_case()
        old=probe.owned_reference_diagnostics(dict(objects=[ob]),users,None,counted)
        self.assertEqual(len(old["bad_owned_users"]),1)
        qualified=probe.qualified_registry_instance_references(cap,scene,users,counted)
        self.assertEqual(set(qualified),{10})
        new=probe.owned_reference_diagnostics(dict(objects=[ob]),users,None,counted,
            declared_instances={10},qualified_instances=qualified)
        self.assertEqual(new["bad_owned_users"],[])
        self.assertFalse(new["rows"][0]["accepted_by_existing_predicate"])
        self.assertTrue(new["rows"][0]["accepted_by_current_predicate"])
        self.assertEqual(new["rows"][0]["owner_count"],2)

    def test_weak_scene_proof_refuses_each_unqualified_reference_or_structural_state(self):
        import resident_pool_probe as probe
        faults=("wrong_users","unknown_owner","foreign_scene","second_collection","no_scene_membership",
                "no_layer_membership","fake","extra","parent","constraint","modifier","data",
                "keeper","undeclared","wrong_parent","missing_light_ref")
        for fault in faults:
            cap,scene,collection,ob,users,counted=self.weak_scene_case()
            if fault=="wrong_users": ob.users=2
            if fault=="unknown_owner": users[ob].add(Native(90))
            if fault=="foreign_scene": users[ob]={collection,Native(71,kind="SCENE")}
            if fault=="second_collection": ob.users_collection=(collection,Native(32,kind="COLLECTION"))
            if fault=="no_scene_membership": scene.objects=[]
            if fault=="no_layer_membership": scene.view_layers[0].objects=[]
            if fault=="fake": ob.use_fake_user=True
            if fault=="extra": ob.use_extra_user=True
            if fault=="parent": ob.parent=Native(90)
            if fault=="constraint": ob.constraints=[object()]
            if fault=="modifier": ob.modifiers=[object()]
            if fault=="data": ob.data=item(21)
            if fault=="keeper": cap.resident_registry.owners[10]["kind"]="registry_keeper"
            if fault=="undeclared": cap.resident_registry.owners={}
            if fault=="wrong_parent": counted[30]["parents"]=[dict(pointer=99)]
            if fault=="missing_light_ref": counted[30]["light_link_references"]=3
            with self.subTest(fault=fault):
                qualified=probe.qualified_registry_instance_references(cap,scene,users,counted)
                self.assertEqual(qualified,{})
                result=probe.owned_reference_diagnostics(dict(objects=[ob]),users,None,counted,
                    declared_instances={10},qualified_instances=qualified)
                self.assertEqual(len(result["bad_owned_users"]),1)

    def test_bad_reference_diagnostic_publishes_flags_and_actual_owner_set_without_allowance(self):
        import resident_pool_probe as probe
        owner=Native(90)
        ob=Native(10)
        ob.users=2
        actual=probe.owned_reference_diagnostics(dict(objects=[ob]),{ob:{owner}},None,{})
        self.assertEqual(len(actual["bad_owned_users"]),1)
        row=actual["bad_owned_users"][0]
        self.assertEqual((row["users"],row["owner_count"]),(2,1))
        self.assertFalse(row["accepted_by_existing_predicate"])
        self.assertFalse(row["extra"])
        self.assertEqual(row["incoming_owners"][0]["pointer"],90)
        allowed=probe.owned_reference_diagnostics(dict(objects=[ob]),{ob:{owner}},None,{10:dict(explicit=True)})
        self.assertEqual(allowed["bad_owned_users"],[])
        self.assertTrue(allowed["rows"][0]["qualified_counted_collection"])

    def test_owner_set_overcount_is_observed_not_silently_permitted(self):
        import resident_pool_probe as probe
        ob=Native(10)
        actual=probe.owned_reference_diagnostics(dict(objects=[ob]),{ob:{Native(90),Native(91)}},None,{})
        self.assertEqual((actual["bad_owned_users"][0]["users"],actual["bad_owned_users"][0]["owner_count"]),(1,2))


class RegistryTests(unittest.TestCase):
    def make(self):
        mesh = item(20, name="derived", users=3, use_fake_user=False, use_extra_user=False, materials=[item(50)])
        slot = item(30,objects=[])
        master = item(31,objects=[])
        first = Native(10, data=mesh)
        first.users_collection = (slot,)
        handle = subject.ResidentObjectHandle(first)
        keepers = [Native(11, data=mesh), Native(12, data=mesh)]
        for ob in keepers:
            ob.users_collection = (master,)
            for flag in subject.VISIBILITY: setattr(ob, flag, flag == "visible_camera")
        lights = [Native(40,kind="LIGHT",data=item(60,energy=100.)),Native(41,kind="LIGHT",data=item(61,energy=55.))]
        for ob in lights:
            ob.users_collection = (master,)
            ob.light_linking = NS(receiver_collection=slot,blocker_collection=slot)
        slot.objects=[first]
        master.objects=[*keepers,*lights]
        light_handles = [subject.ResidentLightHandle(ob) for ob in lights]
        key = (100, (50,), "source")
        cap = NS(phase=96, s=NS(collection=master), _slots=[dict(collection=slot,lights=light_handles)],
            tile_geometry={key:(mesh, mesh.materials, None)}, _parking=None,
            cam=NS(cam=NS(matrix_world=first.matrix_world, data=NS(clip_start=.1))))
        cap._owned = dict(objects={o.as_pointer():o for o in [first,*keepers,*lights]},
            collections={slot.as_pointer():slot},lights={o.data.as_pointer():o.data for o in lights})
        cap.source_lights = []
        bpy = NS(data=NS(objects=[first, *keepers, *lights],collections=[slot],scenes=[NS(collection=master)]))
        registry = subject.ResidentGeometryRegistry(cap, bpy)
        registry.frozen = True
        registry.instances = {("instance",):handle}
        registry.keepers = {subject.pointer(o):o for o in keepers}
        registry.owners = {10:dict(kind="registry_instance", slot=0, mesh=20),
            11:dict(kind="registry_keeper", mesh=20),12:dict(kind="registry_keeper", mesh=20)}
        registry.mesh_bindings = {key:20}
        registry.mesh_materials = {20:(50,)}
        registry.expected_users = {20:3}
        registry.keeper_matrices = {subject.pointer(o):o.matrix_world for o in keepers}
        registry.keeper_bounds = {subject.pointer(o):((-1.,-1.,0.),(1.,1.,0.)) for o in keepers}
        # Fixture camera is at z5; park keepers at z10, strictly behind it.
        for ob in keepers:
            ob.matrix_world = ((1.,0.,0.,0.),(0.,1.,0.,0.),(0.,0.,1.,10.),(0.,0.,0.,1.))
        registry.keeper_matrices = {subject.pointer(o):o.matrix_world for o in keepers}
        registry.camera_state = (first.matrix_world,.1)
        registry.light_bindings = {o.as_pointer():(o.data.as_pointer(),0) for o in lights}
        return registry, cap, bpy, mesh, first, keepers

    def test_explicit_native_owner_classes_and_reference_counts_validate(self):
        registry, cap, bpy, mesh, *_ = self.make()
        result = registry.validate()
        self.assertEqual((result["meshes"],result["instances"],result["keepers"]),(1,1,2))
        owners = registry.ownership([mesh])[0]
        self.assertEqual({x["classification"] for x in owners["owners"]}, {"registry_instance","registry_keeper"})
        self.assertEqual(owners["users_minus_object_owners"], 0)

    def test_validate_never_calls_per_object_collection_getter(self):
        registry, cap, bpy, *_ = self.make()
        class GetterTrap(Native):
            @property
            def users_collection(self):raise AssertionError("Repeated per-Object collection scan")
        for ob in bpy.data.objects:object.__setattr__(ob,"__class__",GetterTrap)
        self.assertTrue(registry.validate()["complete"])

    def test_unknown_direct_collection_or_scene_master_is_not_filtered_out(self):
        for kind in ("orphan", "linked_hidden", "foreign_scene", "light"):
            reg,cap,bpy,mesh,first,_=self.make()
            ob=cap._slots[0]["lights"][0].native if kind=="light" else first
            foreign=item(999,objects=[ob],library=item(88),hide_viewport=True)
            if kind=="foreign_scene":bpy.data.scenes.append(NS(collection=foreign))
            else:bpy.data.collections.append(foreign)
            ob.users=2
            with self.subTest(kind=kind),self.assertRaisesRegex(RuntimeError,"collection|structural"):
                reg.validate()

    def test_partial_empty_membership_requires_zero_actual_users(self):
        reg,cap,bpy,mesh,first,_=self.make();cap._slots[0]["collection"].objects=[]
        with self.assertRaisesRegex(RuntimeError,"foreign"):reg.structural_preflight(partial=True)
        first.users=0
        self.assertTrue(reg.structural_preflight(partial=True)["complete"])
        first.users=1
        with self.assertRaisesRegex(RuntimeError,"foreign"):reg.structural_preflight(partial=True)

    def test_membership_enumeration_failure_refuses_before_cleanup_mutation(self):
        reg,old,bpy,mesh,first,_=self.make()
        class Broken:
            def __getitem__(self,key):raise RuntimeError("Controlled collection iteration failure")
        bpy.data.collections.append(item(999,objects=Broken()))
        class Cap(subject.ResidentCaptureMixin):pass
        cap=Cap();cap.__dict__.update(old.__dict__);cap.resident_registry=reg;cap.render_backend=None;reg.cap=cap
        parked=[];cap._park=lambda ob:parked.append(ob)
        with self.assertRaisesRegex(RuntimeError,"Controlled"):cap._release_meshes()
        self.assertEqual(parked,[])

    def test_foreign_structural_and_material_changes_fail(self):
        for fault in ("material", "data", "keeper_matrix", "keeper_flags", "count", "collection", "foreign_user", "keeper_link", "camera"):
            reg, cap, bpy, mesh, first, keepers = self.make()
            if fault == "material": mesh.materials = [item(88)]
            if fault == "data": keepers[0].data = item(99)
            if fault == "keeper_matrix": keepers[0].matrix_world = ((1.,0.,0.,0.),(0.,1.,0.,0.),(0.,0.,1.,0.),(0.,0.,0.,1.))
            if fault == "keeper_flags": keepers[0].visible_shadow = True
            if fault == "count": reg.owners.pop(12)
            if fault == "collection":
                cap._slots[0]["collection"].objects=[]
                bpy.data.collections.append(item(99,objects=[first]))
            if fault == "foreign_user": mesh.users += 1
            if fault == "keeper_link": keepers[0].material_slots[0].link = "OBJECT"
            if fault == "camera": cap.cam.cam.data.clip_start = 20.
            with self.subTest(fault=fault), self.assertRaises(RuntimeError): reg.validate()

    def test_foreign_owner_is_labelled_and_never_renamed_pool_slot(self):
        registry, cap, bpy, mesh, *_ = self.make()
        bpy.data.objects.append(Native(99,data=mesh))
        mesh.users += 1
        row = registry.ownership([mesh])[0]
        self.assertIn("foreign_object", [o["classification"] for o in row["owners"]])
        self.assertNotIn("pool_slot", [o["classification"] for o in row["owners"]])

    def test_light_data_link_energy_parent_or_native_hide_mutation_refuses(self):
        for fault in ("data","receiver","blocker","energy","parent","hide"):
            reg,cap,*_ = self.make()
            light = cap._slots[0]["lights"][0].native
            if fault == "data": light.data = item(99,energy=0.)
            if fault == "receiver": light.light_linking.receiver_collection = item(99)
            if fault == "blocker": light.light_linking.blocker_collection = item(99)
            if fault == "energy": light.data.energy = 7.
            if fault == "parent": light.parent = item(90)
            if fault == "hide": light.hide_render = True
            with self.subTest(fault=fault), self.assertRaises(RuntimeError): reg.validate()

    def test_geometry_key_includes_coordinate_recipe(self):
        proto = NS(data=item(10))
        a = NS(prototype=proto,materials=[item(20)],coordinate_source="a")
        b = NS(prototype=proto,materials=a.materials,coordinate_source="b")
        self.assertNotEqual(subject.ResidentGeometryRegistry.mesh_key(a),subject.ResidentGeometryRegistry.mesh_key(b))

    def test_wrong_render_modes_refuse_before_any_native_or_registry_work(self):
        class Cap(subject.ResidentCaptureMixin): pass
        cap = Cap()
        with self.assertRaisesRegex(RuntimeError,"PBR2x"): cap._stream(lambda:None,mode="hybrid1x")
        with self.assertRaisesRegex(RuntimeError,"PBR2x"): cap._render_arm(None,None,"geometry2x",{})
        self.assertFalse(hasattr(cap,"resident_registry"))

    def test_swapped_keepers_refuse_even_with_balanced_mesh_user_counts(self):
        reg, cap, bpy, mesh, first, keepers = self.make()
        other = item(21,name="other",users=2,use_fake_user=False,use_extra_user=False,materials=mesh.materials)
        more = [Native(13,data=other),Native(14,data=other)]
        for ob in more:
            ob.users_collection = keepers[0].users_collection
            ob.matrix_world = keepers[0].matrix_world
            for flag in subject.VISIBILITY: setattr(ob,flag,flag=="visible_camera")
            reg.keepers[ob.as_pointer()] = ob
            reg.owners[ob.as_pointer()] = dict(kind="registry_keeper",mesh=21)
            reg.keeper_matrices[ob.as_pointer()] = ob.matrix_world
            reg.keeper_bounds[ob.as_pointer()] = reg.keeper_bounds[11]
        bpy.data.objects.extend(more)
        cap.s.collection.objects.extend(more)
        reg.mesh_materials[21] = (50,)
        reg.expected_users[21] = 2
        reg.mesh_bindings[(101,(50,),"other")] = 21
        cap.tile_geometry[(101,(50,),"other")] = (other,other.materials,None)
        reg.validate()
        keepers[0].data,more[0].data = other,mesh
        with self.assertRaisesRegex(RuntimeError,"fixed Mesh"): reg.validate()

    def test_cleanup_refuses_foreign_parent_before_any_park_or_native_import(self):
        reg, old, bpy, mesh, first, keepers = self.make()
        class Cap(subject.ResidentCaptureMixin): pass
        cap = Cap()
        cap.__dict__.update(old.__dict__)
        cap.resident_registry = reg
        cap.render_backend = None
        reg.cap = cap
        called = []
        cap._park = lambda ob: called.append(ob)
        first.parent = item(90)
        with self.assertRaisesRegex(RuntimeError,"foreign"): cap._release_meshes()
        self.assertEqual(called,[])

    def test_release_is_idempotent_and_active_backend_or_next_snapshot_refuse(self):
        reg, old, *_ = self.make()
        class Cap(subject.ResidentCaptureMixin): pass
        cap = Cap()
        cap.__dict__.update(old.__dict__)
        cap.resident_registry = reg
        cap.render_backend = object()
        reg.cap = cap
        with self.assertRaisesRegex(RuntimeError,"backend"): cap._release_meshes()
        with self.assertRaisesRegex(RuntimeError,"one pose"): cap.snapshot(97)
        reg.released = True
        self.assertTrue(cap._release_meshes()["already_released"])

    def test_partial_preflight_qualifies_only_registered_source_mesh_or_parking(self):
        reg, cap, bpy, mesh, first, keepers = self.make()
        reg.frozen = False
        reg.owners[10]["prototype_mesh"] = 200
        first.data = item(200)
        reg.structural_preflight(partial=True)
        first.data = item(999)
        with self.assertRaisesRegex(RuntimeError,"fixed Mesh"): reg.structural_preflight(partial=True)

    def test_cold_module_import_has_no_blender_numpy_or_source_constructor(self):
        code = "import runpy,sys;runpy.run_path(sys.argv[1],run_name='cold');assert 'bpy' not in sys.modules and 'numpy' not in sys.modules and 'hybrid_batch' not in sys.modules"
        result = subprocess.run([sys.executable,"-I","-B","-c",code,str(HERE/"resident_pool.py")],capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        result = subprocess.run([sys.executable,"-I","-B","-c",code,str(HERE/"resident_pool_probe.py")],capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)


if __name__ == "__main__":
    unittest.main()
