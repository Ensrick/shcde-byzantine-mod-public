"""Derived-only head LOD controls; named bpy/RNA boundaries, never a renderer."""
import ast
import copy
import importlib.abc
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import head_lod_probe as probe


class Property:
    def __init__(self, name, kind, *, readonly=False, array=False, length=0):
        self.identifier, self.type, self.is_readonly = name, kind, readonly
        self.is_array, self.array_length = array, length


class Modifier:
    """Writable RNA values and pointer identities supplied by a named fake."""
    serial = 100
    def __init__(self, kind, name=None, **settings):
        Modifier.serial += 1
        self.pointer = Modifier.serial
        self.name, self.type = name or kind, kind
        self.show_viewport = self.show_render = True
        self.settings = dict(settings)
        for key, value in settings.items():
            setattr(self, key, value)
        properties = [Property("rna_type", "POINTER", readonly=True),
            Property("name", "STRING"), Property("type", "ENUM", readonly=True),
            Property("show_viewport", "BOOLEAN"), Property("show_render", "BOOLEAN")]
        for key, value in settings.items():
            kind = ("BOOLEAN" if type(value) is bool else "INT" if type(value) is int else "FLOAT"
                if type(value) is float else "ENUM" if key == "subdivision_type" else "STRING"
                if isinstance(value, str) else "POINTER")
            properties.append(Property(key, kind))
        self.bl_rna = NS(properties=properties)
    def as_pointer(self):
        return self.pointer


class Sockets(list):
    def __getitem__(self,key):
        return next(socket for socket in self if socket.name==key) if isinstance(key,str) else super().__getitem__(key)
    def get(self,key,default=None):
        return next((socket for socket in self if socket.name==key),default)


def graph_node(kind,name,inputs=(),outputs=(),**fields):
    def socket(label,value):return NS(name=label,identifier=label,default_value=value,links=[],is_linked=False)
    node=NS(type=kind,name=name,bl_idname="ShaderNode"+kind,inputs=Sockets(socket(label,value) for label,value in inputs),
        outputs=Sockets(socket(label,value) for label,value in outputs),**fields)
    node.as_pointer=lambda:id(node)
    return node


def explicit_uv_material():
    """Named leaf-node graph fake with the actual R91 multiply wiring."""
    uv=graph_node("UVMAP","R91 Existing horse armor UV",outputs=[("UV",(0.,0.,0.))],
        uv_map="Fitted_armor_lamellae",from_instancer=False)
    multiply=graph_node("VECT_MATH","R91 Physical rider scale repeats",
        inputs=[("Vector",(0.,0.,0.)),("Vector_001",(2.,3.,1.)),("Vector_002",(0.,0.,0.)),("Scale",1.)],
        outputs=[("Vector",(0.,0.,0.)),("Value",0.)],operation="MULTIPLY")
    images=[graph_node("TEX_IMAGE","Image"+str(i),inputs=[("Vector",(0.,0.,0.))],
        outputs=[("Color",(0.,0.,0.,1.)),("Alpha",1.)],image=NS(name="Native map"+str(i),
            packed_file=None,as_pointer=lambda i=i:500+i,source="FILE",filepath="owned-native-map",
            colorspace_settings=NS(name="Non-Color"),alpha_mode="STRAIGHT",use_view_as_render=False,is_dirty=False),
        projection="FLAT",extension="REPEAT",interpolation="Linear") for i in range(4)]
    normal=graph_node("NORMAL_MAP","Native normal",inputs=[("Strength",1.),("Color",(.5,.5,1.,1.))],
        outputs=[("Normal",(0.,0.,1.))],uv_map="Fitted_armor_lamellae",space="TANGENT")
    bsdf=graph_node("BSDF_PRINCIPLED","Native PBR",inputs=[("Base Color",(.8,.8,.8,1.)),("Metallic",0.),
        ("Roughness",.5),("Alpha",1.),("Normal",(0.,0.,0.)),("Emission Color",(0.,0.,0.,1.)),("Emission Strength",0.)],
        outputs=[("BSDF",None)])
    output=graph_node("OUTPUT_MATERIAL","Output",inputs=[("Surface",None),("Volume",None),("Displacement",0.)],
        is_active_output=True)
    nodes=[uv,multiply,*images,normal,bsdf,output];links=[]
    def link(origin,source,dest,target):
        before=origin.outputs[source] if isinstance(source,str) else origin.outputs[source]
        after=dest.inputs[target] if isinstance(target,str) else dest.inputs[target]
        item=NS(from_node=origin,from_socket=before,to_node=dest,to_socket=after,is_valid=True)
        before.links.append(item);after.links.append(item);before.is_linked=after.is_linked=True;links.append(item)
    link(uv,"UV",multiply,0)
    for image in images:link(multiply,"Vector",image,"Vector")
    for image,target in zip(images[:3],("Base Color","Metallic","Roughness")):link(image,"Color",bsdf,target)
    link(images[3],"Color",normal,"Color");link(normal,"Normal",bsdf,"Normal");link(bsdf,"BSDF",output,"Surface")
    material=NS(name="Native head material",use_nodes=True,node_tree=NS(nodes=nodes,links=links),cycles=NS())
    return material,NS(uv=uv,multiply=multiply,images=images,normal=normal,bsdf=bsdf,output=output,link=link)


def experimental_exception():
    """Synthetic shape of the observed head exception; no native proof implied."""
    def field(count,width=1,dtype="int32",sha="c"*64):return dict(count=count,width=width,dtype=dtype,sha256=sha)
    reference=dict(vertices=field(36670,3,"float32"),edges=field(72728,2),loops=field(145456),
        triangles=field(72728,3),triangle_loops=field(72728,3),corner_normals=field(145456,3,"float32"),
        polygons={name:field(36364,dtype="bool" if name=="use_smooth" else "int32")
            for name in ("loop_start","loop_total","material_index","use_smooth")},
        attributes={"Fitted_armor_lamellae":dict(type="FLOAT2",domain="CORNER",count=145456,
            fields=dict(vector=field(145456,2,"float32","a"*64)))},
        uv_layers=[["Fitted_armor_lamellae",True]],settings=dict(has_custom_normals=False,normals_domain="POINT",
            use_auto_texspace=True,texspace_location=[0.,1.,2.],texspace_size=[1.,2.,3.]))
    copied=copy.deepcopy(reference)
    copied["attributes"]["Fitted_armor_lamellae"]["fields"]["vector"]["sha256"]="b"*64
    copied["settings"]["texspace_location"]=[.1,1.1,2.1]
    copied["settings"]["texspace_size"]=[1.1,2.1,3.1]
    def array(sha):return dict(shape=[145456,2],dtype="float32",bytes=1163648,sha256=sha)
    raw=[dict(path=path,before=array("a"*64),after=array("b"*64),same_layout=True,
        byte_changes=16,value_changes=16,finite_pairs=290912,nonfinite_pattern_changes=0,
        maximum_absolute=7.450580596923828e-9,mean_absolute=4.0977783505246e-13,maximum_finite_ulp=1)
        for path in ("attributes/Fitted_armor_lamellae/vector","uv/0/Fitted_armor_lamellae")]
    diagnostics=dict(changed_receipt_fields=probe.receipt_differences(reference,copied),changed_raw_fields=raw,
        initial_reference_receipt=reference,initial_copied_receipt=copied)
    flags=dict(verified=True,generated_dependency=False,uv_map="Fitted_armor_lamellae")
    shader=dict(flags,materials=[dict(flags)])
    return reference,copied,diagnostics,shader


def source_object():
    return NS(type="MESH", name=probe.TARGET, data=NS(shape_keys=None),
        modifiers=[Modifier("ARMATURE", object=NS(name="Native rig", as_pointer=lambda: 81)),
            Modifier("SUBSURF", subdivision_type="SIMPLE", levels=1, render_levels=1),
            Modifier("SOLIDIFY", thickness=.005, offset=0.)])


class Coordinates:
    def __init__(self, count, value=0.):
        self.count, self.value = count, value
    def __len__(self):
        return self.count
    def foreach_get(self, key, target):
        if key != "co":
            raise AssertionError("Unexpected coordinate read: "+key)
        target[:] = self.value


class Count:
    def __init__(self, count): self.count = count
    def __len__(self): return self.count


class Mesh:
    """Named source/evaluated mesh fake, not a Blender geometry evaluator."""
    serial = 1000
    def __init__(self, world, vertices=100, triangles=200, stamp="base"):
        Mesh.serial += 1
        self.pointer, self.world = Mesh.serial, world
        self.users, self.use_fake_user, self.shape_keys = 0, False, None
        self.vertices, self.loop_triangles = Coordinates(vertices), Count(triangles)
        self.materials, self.stamp = [world.material], stamp
        world.meshes.append(self)
    def as_pointer(self): return self.pointer
    def copy(self):
        self.world.events.append("copy_mesh")
        if self.world.failure == "mesh_copy": raise RuntimeError("fake mesh copy failure")
        return Mesh(self.world, len(self.vertices), len(self.loop_triangles), self.stamp)


class Object:
    serial = 2000
    def __init__(self, world, mesh, *, modifiers=(), name="derived"):
        Object.serial += 1
        self.pointer, self.world = Object.serial, world
        self.name, self.type, self._data = name, "MESH", None
        self.data = mesh
        self.modifiers, self.constraints = list(modifiers), []
        self.parent, self.parent_type, self.parent_bone = None, "OBJECT", ""
        self.matrix_world = np.eye(4)
        self.hide_render, self.hide_viewport, self.use_fake_user = True, False, False
        self.visible_camera, self.visible_shadow, self.visible_diffuse = False, True, True
        self.visible_glossy, self.visible_transmission, self.visible_volume_scatter = True, True, True
        self.color, self.pass_index, self.instance_type = (.1, .2, .3, 1.), 7, "NONE"
        self.users_collection = []
        world.objects.append(self)
    def as_pointer(self): return self.pointer
    @property
    def data(self): return self._data
    @data.setter
    def data(self, value):
        if self._data is not None: self._data.users -= 1
        self._data = value
        if value is not None: value.users += 1
    @property
    def material_slots(self):
        return [NS(link="DATA", material=material) for material in self.data.materials]
    def is_modified(self, scene, mode): return False
    def hide_set(self, value): self.hidden = value
    def copy(self):
        self.world.events.append("copy_object")
        if self.world.failure == "object_copy": raise RuntimeError("fake object copy failure")
        if self.world.failure == "object_alias": return self
        modifiers = [Modifier(m.type, name=m.name, **m.settings) for m in self.modifiers]
        result = Object(self.world, self.data, modifiers=modifiers)
        result.parent, result.parent_type, result.parent_bone = self.parent, self.parent_type, self.parent_bone
        result.matrix_world = self.matrix_world.copy()
        return result
    def evaluated_get(self, graph):
        self.world.events.append("evaluated")
        if graph.revision != self.world.revision or self.world.last_update != self.world.revision:
            raise AssertionError("Evaluation used stale graph or skipped view-layer update")
        self.world.evaluation_graphs.append(graph)
        return NS(original=self, graph=graph, matrix_world=self.matrix_world.copy())


class Objects(list):
    def __init__(self, world): super().__init__(); self.world = world
    def remove(self, obj, *, do_unlink):
        if not do_unlink: raise AssertionError("Owned temporary object must unlink itself")
        self.world.events.append("remove_object")
        obj.data = None
        for collection in list(obj.users_collection): collection.objects.members.remove(obj)
        obj.users_collection.clear()
        super().remove(obj)


class Meshes(list):
    def __init__(self, world): super().__init__(); self.world = world
    def new_from_object(self, evaluated, *, preserve_all_data_layers, depsgraph):
        self.world.events.append("new_from_object")
        if not preserve_all_data_layers or depsgraph is not evaluated.graph:
            raise AssertionError("Exact evaluated object, fresh graph and all native data layers required")
        index = len(self.world.evaluation_graphs)
        if self.world.failure == "evaluation_"+str(index): raise RuntimeError("fake evaluated mesh failure")
        sub = evaluated.original.modifiers[1]
        full = sub.show_viewport is True and sub.show_render is True
        stamp = "different_uv" if self.world.failure == "baseline_drift" and full else "full" if full else "coarse"
        return Mesh(self.world, 36670 if full else 100, 72728 if full else 200, stamp)
    def remove(self, mesh, *, do_unlink):
        if do_unlink or mesh.users: raise AssertionError("Mesh removal requires unused explicitly owned data")
        self.world.events.append("remove_mesh")
        super().remove(mesh)


class World:
    def __init__(self, failure=None):
        self.failure, self.events, self.revision, self.last_update = failure, [], 0, -1
        self.evaluation_graphs = []
        self.material = NS(name="Native material", as_pointer=lambda: 90)
        self.objects, self.meshes = Objects(self), Meshes(self)
        self.collection = NS()
        def link(obj):
            self.events.append("link")
            if self.failure == "link": raise RuntimeError("fake link failure")
            self.revision += 1
            self.collection.objects.members.append(obj); obj.users_collection.append(self.collection)
        self.collection.objects = NS(link=link, members=[])
        source = source_object()
        self.source = Object(self, Mesh(self), modifiers=source.modifiers, name=probe.TARGET)
        self.baseline = Object(self, Mesh(self, 36670, 72728, "full"))
        self.cap = NS(sources={probe.TARGET:self.source}, clones={probe.TARGET:self.baseline},
            points={probe.TARGET:np.zeros((36670,3))}, s=NS(collection=self.collection))
        def update():
            self.events.append("update"); self.revision += 1; self.last_update = self.revision
        def graph():
            self.events.append("graph"); return NS(revision=self.revision)
        self.bpy = NS(data=NS(objects=self.objects, meshes=self.meshes),
            context=NS(view_layer=NS(update=update), evaluated_depsgraph_get=graph))


def receipt(mesh, numpy):
    """Mesh hashing boundary is controlled; actual Blender fields are not mocked as proven."""
    return dict(vertices=dict(count=len(mesh.vertices)), triangles=dict(count=len(mesh.loop_triangles)),
        uv_layers=[("NativeUV", True)], attributes={}, geometry=mesh.stamp)


class HeadCopyTests(unittest.TestCase):
    def build(self, world):
        return probe.HeadCopy(world.cap, world.bpy, np)

    def test_owned_full_evaluation_matches_baseline_before_only_copied_simple_is_disabled(self):
        world = World()
        protected_objects = set(world.objects); protected_meshes = set(world.meshes)
        source_before = probe.modifier_state(world.source, identities=True)
        with patch.object(probe.parent, "mesh_receipt", side_effect=receipt):
            head = self.build(world)
            candidate, proof = head.build()
            self.assertEqual((len(candidate.vertices), len(candidate.loop_triangles)), (100, 200))
            self.assertEqual(probe.modifier_state(world.source, identities=True), source_before)
            self.assertIsNone(head.object); self.assertIsNone(head.base_mesh); self.assertIsNone(head.probe_mesh)
            self.assertIs(head.candidate, candidate)
            self.assertEqual(len(world.evaluation_graphs), 2)
            self.assertIsNot(world.evaluation_graphs[0], world.evaluation_graphs[1])
            self.assertEqual(world.events.count("update"), 2)
            self.assertLess(world.events.index("link"), world.events.index("update"))
            self.assertEqual(proof["reference_triangles"], 72728)
            self.assertEqual(proof["candidate_triangles"], 200)
            self.assertEqual(set(world.objects), protected_objects)
            self.assertEqual(set(world.meshes), protected_meshes|{candidate})
            taken = head.take_candidate()
            self.assertIs(taken, candidate); self.assertIsNone(head.candidate)
            self.assertTrue(head.close()["complete"])
            self.assertIn(candidate, world.meshes)  # Ownership transferred; HeadCopy may not delete it.
            with self.assertRaises(RuntimeError): head.take_candidate()

    def test_ineligible_source_refuses_before_any_object_or_mesh_copy(self):
        world = World(); world.source.modifiers[1].levels = 2
        with patch.object(probe.parent, "mesh_receipt", side_effect=receipt):
            head = self.build(world)
            with self.assertRaisesRegex(RuntimeError, "SIMPLE level1"): head.build()
            self.assertEqual(world.events, [])
            self.assertTrue(head.close()["complete"])

    def test_wrong_baseline_uv_or_evaluation_failure_never_yields_candidate_and_close_reclaims_only_owned_ids(self):
        for failure in ("object_copy", "mesh_copy", "link", "evaluation_1", "baseline_drift", "evaluation_2"):
            with self.subTest(failure=failure):
                world = World(failure)
                protected_objects, protected_meshes = set(world.objects), set(world.meshes)
                source_before = probe.modifier_state(world.source, identities=True)
                with patch.object(probe.parent, "mesh_receipt", side_effect=receipt):
                    head = self.build(world)
                    with self.assertRaises(RuntimeError): head.build()
                    self.assertTrue(head.close()["complete"])
                self.assertEqual(set(world.objects), protected_objects)
                self.assertEqual(set(world.meshes), protected_meshes)
                self.assertEqual(probe.modifier_state(world.source, identities=True), source_before)

    def test_untransferred_candidate_is_cleaned_but_external_users_and_protected_alias_are_preserved(self):
        with patch.object(probe.parent, "mesh_receipt", side_effect=receipt):
            world = World(); head = self.build(world); candidate, _ = head.build()
            self.assertTrue(head.close()["complete"]); self.assertNotIn(candidate, world.meshes)
            world = World(); head = self.build(world); candidate, _ = head.build()
            foreign = Object(world, candidate)
            with self.assertRaisesRegex(RuntimeError, "used owned"):
                head.close()
            self.assertIn(candidate, world.meshes); self.assertIs(foreign.data, candidate)
            world = World("object_alias"); head = self.build(world)
            with self.assertRaisesRegex(RuntimeError, "protected"): head.build()
            with self.assertRaises(RuntimeError): head.close()
            self.assertIn(world.source, world.objects)

    def test_source_modifier_or_mesh_mutation_refuses_guard(self):
        for mutate in (lambda w: setattr(w.source.modifiers[1], "show_render", False),
                lambda w: setattr(w.source.data, "stamp", "changed_source"),
                lambda w: w.source.data.materials.__setitem__(0,NS(name="Foreign material",as_pointer=lambda:91))):
            world = World()
            with patch.object(probe.parent, "mesh_receipt", side_effect=receipt):
                head = self.build(world); mutate(world)
                with self.assertRaisesRegex(RuntimeError, "Original head source"): head.assert_source()

    def test_coordinate_proxy_uses_candidate_world_points_without_overwriting_original_points(self):
        original = np.arange(12, dtype=np.float64).reshape(4,3)
        candidate = np.array([[9., 7., 5.], [1., 3., 5.]])
        seen = []
        class Cap:
            def _coordinate_attributes(self, name, mesh, case):
                seen.append((self, name, mesh, case))
                self.assert_points = self.points[name]
        cap = Cap(); cap.points = {probe.TARGET:original}
        cap.material = object(); cap.coordinate_by_copy = {8:12}; cap.coordinate_matrices = {12:np.eye(4)}
        mesh, case = object(), {"native_case":"same"}
        probe.coordinate_attributes(cap, mesh, candidate, case)
        self.assertIs(cap.points[probe.TARGET], original)
        proxy, name, seen_mesh, seen_case = seen[0]
        self.assertIsNot(proxy, cap)
        self.assertIs(proxy.points[probe.TARGET], candidate)
        self.assertIs(proxy.coordinate_matrices, cap.coordinate_matrices)
        self.assertEqual((name,seen_mesh,seen_case), (probe.TARGET,mesh,case))

    def test_actual_pool_coordinate_baker_receives_and_bakes_lower_topology_points(self):
        path = Path(probe.__file__).with_name("hybrid_batch.py")
        tree = ast.parse(path.read_text(encoding="utf-8"))
        pool = next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=="_Pool")
        method = next(node for node in pool.body if isinstance(node,ast.FunctionDef) and node.name=="_coordinate_attributes")
        namespace = {"np":np}
        exec(compile(ast.Module(body=[method],type_ignores=[]),str(path),"exec"),namespace)
        class Cap:
            _coordinate_attributes = namespace["_coordinate_attributes"]
        class Attributes(dict):
            def new(self, name, kind, domain):
                if (kind,domain)!=("FLOAT_VECTOR","POINT"):raise AssertionError("Native coordinate format changed")
                attribute=NS(data=NS(foreach_set=lambda key,values:self.values.append((key,values.copy()))))
                self[name]=attribute
                return attribute
        attributes=Attributes();attributes.values=[]
        cap=Cap();cap.coordinate_by_copy={71:9}
        frame=np.eye(4);frame[:3,:3]=np.diag([2.,4.,5.]);frame[:3,3]=(1.,2.,3.)
        cap.coordinate_matrices={9:NS(inverted=lambda:np.linalg.inv(frame))}
        node=NS(type="TEX_COORD",object=NS(as_pointer=lambda:71),outputs={"Object":NS(is_linked=True)})
        cap.material=lambda source:NS(node_tree=NS(nodes=[node]))
        cap.points={probe.TARGET:np.full((36670,3),999.)}
        points=np.array([[3.,10.,18.],[5.,14.,23.]])
        mesh=NS(attributes=attributes)
        probe.coordinate_attributes(cap,mesh,points,{"slots":{probe.TARGET:[object()]}})
        self.assertEqual(set(attributes),{"CAT_Native_Coord_9"})
        self.assertEqual(attributes.values[0][0],"vector")
        self.assertEqual(attributes.values[0][1].dtype,np.float32)
        np.testing.assert_array_equal(attributes.values[0][1].reshape(-1,3),[[1.,2.,3.],[2.,3.,4.]])
        self.assertEqual(cap.points[probe.TARGET].shape,(36670,3))


class BindingTests(unittest.TestCase):
    def adapter(self):
        world = World()
        reference = Mesh(world, 36670, 72728, "full"); candidate = Mesh(world, 100, 200, "coarse")
        targets = [Object(world, reference) for _ in range(4)]
        adapter = probe.HeadLODAdapter.__new__(probe.HeadLODAdapter)
        adapter.head = NS(assert_source=lambda:None)
        adapter.mesh, adapter.targets, adapter.bpy = candidate, [dict(object=o,data=reference,color=o.color,entry=str(i)) for i,o in enumerate(targets)], world.bpy
        adapter.cap = NS(s=NS(objects=world.objects), _owned={"objects":{o.as_pointer():o for o in targets}})
        adapter.non_targets = adapter.non_target_state()
        return adapter, world, targets, reference, candidate

    def test_only_hidden_data_changes_and_exact_reference_binding_restores(self):
        adapter, world, targets, reference, candidate = self.adapter()
        before = [{k:copy.deepcopy(getattr(o,k)) for k in ("color","pass_index","matrix_world","visible_camera", "visible_shadow","visible_diffuse","visible_glossy","visible_transmission","visible_volume_scatter")} for o in targets]
        adapter.apply(True)
        self.assertTrue(all(o.data is candidate for o in targets))
        self.assertEqual(adapter.binding_receipt()["distinct_data_ids"], 1)
        for obj, record in zip(targets, before):
            for key, value in record.items():
                np.testing.assert_equal(getattr(obj,key), value)
        adapter.restore()
        self.assertTrue(all(o.data is reference for o in targets))
        self.assertTrue(adapter.binding_receipt()["camera_hidden_only"])
        with self.assertRaises(ValueError): adapter.apply(1)

    def test_visible_target_or_foreign_mesh_user_refuses_binding_receipt(self):
        adapter, world, targets, reference, candidate = self.adapter()
        targets[0].visible_camera = True
        with self.assertRaisesRegex(RuntimeError, "camera-hidden"): adapter.binding_receipt()
        targets[0].visible_camera = False
        foreign = Object(world, reference)
        with self.assertRaisesRegex(RuntimeError, "camera-hidden"): adapter.binding_receipt()
        self.assertIs(foreign.data, reference)

    def test_source_guard_failure_still_attempts_every_reference_data_restore(self):
        adapter, world, targets, reference, candidate = self.adapter()
        adapter.apply(True)
        def refuse(): raise RuntimeError("fake changed source guard")
        adapter.head.assert_source = refuse
        with self.assertRaises((RuntimeError, BaseExceptionGroup)):
            adapter.restore()
        self.assertTrue(all(obj.data is reference for obj in targets))


class EligibilityTests(unittest.TestCase):
    def test_exact_single_simple_level_one_with_native_shell_is_eligible(self):
        source = source_object()
        before = [(m.as_pointer(), vars(m).copy()) for m in source.modifiers]
        self.assertEqual(probe.eligible_simple(source), 1)
        self.assertEqual([(m.as_pointer(), vars(m).copy()) for m in source.modifiers], before)

    def test_wrong_modifier_kind_order_count_level_shell_or_shape_key_refuses_before_copy(self):
        changes = [lambda s: setattr(s, "type", "CURVE"),
            lambda s: s.modifiers.reverse(), lambda s: s.modifiers.pop(),
            lambda s: s.modifiers.append(Modifier("BEVEL")),
            lambda s: setattr(s.modifiers[1], "type", "BEVEL"),
            lambda s: setattr(s.modifiers[1], "subdivision_type", "CATMULL_CLARK"),
            lambda s: setattr(s.modifiers[1], "levels", 0),
            lambda s: setattr(s.modifiers[1], "levels", 2),
            lambda s: setattr(s.modifiers[1], "render_levels", 2),
            lambda s: setattr(s.modifiers[1], "show_viewport", False),
            lambda s: setattr(s.modifiers[1], "show_render", False),
            lambda s: setattr(s.modifiers[0], "show_viewport", False),
            lambda s: setattr(s.modifiers[0], "object", None),
            lambda s: setattr(s.modifiers[2], "show_render", False),
            lambda s: setattr(s.modifiers[2], "thickness", .006),
            lambda s: setattr(s.modifiers[2], "offset", -1.),
            lambda s: setattr(s.data, "shape_keys", NS())]
        for index, change in enumerate(changes):
            source = source_object()
            source.copy = lambda: self.fail("Eligibility may not allocate or copy")
            change(source)
            before = [(m.as_pointer(), vars(m).copy()) for m in source.modifiers]
            with self.subTest(index=index), self.assertRaises((RuntimeError, ValueError)):
                probe.eligible_simple(source)
            self.assertEqual([(m.as_pointer(), vars(m).copy()) for m in source.modifiers], before)

    def test_modifier_receipt_is_plain_json_and_distinguishes_values_from_identity(self):
        first = source_object()
        second = source_object()
        old = probe.modifier_state(first)
        self.assertIsInstance(old, list)
        json.dumps(old, allow_nan=False)
        self.assertEqual(old, probe.modifier_state(second))
        self.assertNotEqual(probe.modifier_state(first, identities=True), probe.modifier_state(second, identities=True))
        second.modifiers[1].show_render = False
        self.assertNotEqual(old, probe.modifier_state(second))
        self.assertEqual(old, probe.modifier_state(first))


class DiagnosticTests(unittest.TestCase):
    def test_float32_pair_preserves_exact_dtype_hashes_finite_patterns_and_signed_ulp(self):
        before=np.array([1.,-1.,0.,np.inf,np.nan],np.float32)
        after=before.copy();after[0]=np.nextafter(before[0],np.float32(np.inf))
        after[1]=np.nextafter(before[1],np.float32(-np.inf));after[2]=-0.;after[4]=0.
        result=probe.array_pair_stats(before,after,np)
        self.assertEqual(result["before"]["dtype"],"float32")
        self.assertEqual(result["before"]["shape"],[5])
        self.assertEqual(result["before"]["sha256"],probe.hashlib.sha256(before.tobytes()).hexdigest())
        self.assertEqual(result["finite_pairs"],3)
        self.assertEqual(result["nonfinite_pattern_changes"],1)
        self.assertEqual(result["maximum_finite_ulp"],1)
        self.assertEqual(result["maximum_absolute"],float(np.spacing(np.float32(1))))
        self.assertTrue(result["byte_changes"]>0)
        self.assertIn("signed zero",result["ulp_definition"])
        json.dumps(result,allow_nan=False)
        layout=probe.array_pair_stats(np.zeros(2,np.float32),np.zeros(2,np.float64),np)
        self.assertFalse(layout["same_layout"])
        self.assertEqual(layout["after"]["dtype"],"float64")

    def test_receipt_paths_distinguish_recursive_metadata_type_and_missing_keys(self):
        before={"settings":{"auto":True},"uv_layers":[["NativeUV",True]]}
        after={"settings":{"auto":False},"uv_layers":[["OtherUV",True]]}
        self.assertEqual({r["path"] for r in probe.receipt_differences(before,after)},
            {"/settings/auto","/uv_layers/0/0"})
        self.assertTrue(probe.receipt_differences({"flag":False},{"flag":0}))
        self.assertTrue(probe.receipt_differences({}, {"new":None}))

    def test_actual_numeric_reader_retains_float32_uv_normals_and_typed_integer_boolean_fields(self):
        from test_variant_field_probe import mesh,Collection
        native=mesh();native.uv_layers[0].data=Collection([NS(uv=(.1,.2)),NS(uv=(.3,.4)),NS(uv=(.5,.6))])
        arrays=probe.mesh_field_arrays(native,np)
        self.assertEqual(arrays["vertices"].shape,(3,3))
        self.assertEqual(arrays["vertices"].dtype,np.float32)
        self.assertEqual(arrays["corner_normals"].dtype,np.float32)
        self.assertEqual(arrays["uv/0/Fitted_armor_lamellae"].dtype,np.float32)
        self.assertEqual(arrays["triangles"].dtype,np.int32)
        self.assertEqual(arrays["polygons/use_smooth"].dtype,np.bool_)
        self.assertEqual(arrays["attributes/sprite_team/value"].dtype,np.float32)
        np.testing.assert_array_equal(arrays["uv/0/Fitted_armor_lamellae"],np.array([[.1,.2],[.3,.4],[.5,.6]],np.float32))
        class Huge:
            def __len__(self):return 2**24
            def foreach_get(self,*args):raise AssertionError("Budget must refuse before numeric allocation/read")
        native.vertices=Huge()
        with self.assertRaisesRegex(RuntimeError,"budget"):probe.mesh_field_arrays(native,np)

    def pair(self, directory, *, arrays=None, receipts=None):
        reference,current=object(),object()
        before=np.array([[.1,.2],[.3,.4]],np.float32);after=before.copy()
        after[0,0]=np.nextafter(after[0,0],np.float32(1))
        fields=arrays or ({"uv/0/NativeUV":before,"vertices":np.zeros((2,3),np.float32)},
            {"uv/0/NativeUV":after,"vertices":np.zeros((2,3),np.float32)})
        states=receipts or ({"uv":{"sha256":"before"},"settings":{"auto":True}},
            {"uv":{"sha256":"after"},"settings":{"auto":True}})
        def numeric(mesh,numpy):return fields[0] if mesh is reference else fields[1]
        def metadata(mesh,numpy):return states[0] if mesh is reference else states[1]
        with patch.object(probe,"mesh_field_arrays",side_effect=numeric),patch.object(probe.parent,"mesh_receipt",side_effect=metadata):
            result=probe.mesh_pair_diagnostics(reference,current,np,Path(directory),"unchanged_copy")
        return result,fields,states

    def test_changed_pair_archive_retains_actual_float32_bits_and_matching_sha_before_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            result,fields,states=self.pair(directory)
            self.assertEqual(result["changed_raw_paths"],["uv/0/NativeUV"])
            self.assertEqual(result["changed_receipt_paths"],["/uv/sha256"])
            report=json.loads((Path(directory)/result["file"]).read_text())
            self.assertTrue(report["strict_gate_unchanged"])
            row=report["changed_raw_fields"][0]
            with np.load(Path(directory)/report["archive"],allow_pickle=False) as raw:
                for side,index in (("before",0),("after",1)):
                    value=raw[row[side+"_array"]]
                    self.assertEqual(value.dtype,np.float32)
                    self.assertEqual(value.tobytes(),fields[index]["uv/0/NativeUV"].tobytes())
                    self.assertEqual(row[side]["sha256"],probe.hashlib.sha256(value.tobytes()).hexdigest())
            self.assertEqual(row["maximum_finite_ulp"],1)
            self.assertEqual(report["raw_bytes"],32)
            self.assertEqual(report["initial_reference_receipt"],states[0])

    def test_metadata_only_difference_creates_no_false_changed_arrays_or_npz(self):
        with tempfile.TemporaryDirectory() as directory:
            same=np.zeros((2,3),np.float32)
            result,_,_=self.pair(directory,arrays=({"vertices":same},{"vertices":same.copy()}),
                receipts=({"settings":{"auto":True}},{"settings":{"auto":False}}))
            self.assertEqual(result["changed_receipt_paths"],["/settings/auto"])
            self.assertEqual(result["changed_raw_paths"],[])
            self.assertIsNone(result["archive"])
            self.assertFalse(list(Path(directory).glob("*.npz")))

    def test_raw_and_receipt_budgets_and_existing_evidence_refuse_before_overwrite(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(probe,"MAX_DIAGNOSTIC_RAW",16):
            with self.assertRaisesRegex(RuntimeError,"64MiB"):self.pair(directory)
            self.assertFalse(list(Path(directory).glob("*.npz")))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"unchanged_copy_mesh_pair.json";path.write_bytes(b"protected evidence")
            with patch.object(probe,"mesh_field_arrays",side_effect=AssertionError("Must refuse before RNA reads")):
                with self.assertRaises(FileExistsError):probe.mesh_pair_diagnostics(object(),object(),np,directory,"unchanged_copy")
            self.assertEqual(path.read_bytes(),b"protected evidence")
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(probe,"mesh_field_arrays") as fields:
                with self.assertRaisesRegex(RuntimeError,"capacity"):
                    probe.mesh_pair_diagnostics(object(),object(),np,directory,"unchanged_copy",
                        receipts=({str(i):0 for i in range(1025)},{str(i):1 for i in range(1025)}))
                fields.assert_not_called()
            with self.assertRaises(ValueError):probe.mesh_pair_diagnostics(object(),object(),np,directory,"../escape")

    def test_actual_headcopy_failure_preserves_progressive_receipts_and_paired_arrays_after_close(self):
        with tempfile.TemporaryDirectory() as directory:
            world=World("baseline_drift");protected=set(world.meshes)
            def arrays(mesh,numpy):
                value=np.array([1.],np.float32)
                if mesh.stamp=="different_uv":value[0]=np.nextafter(value[0],np.float32(2))
                return {"uv/0/NativeUV":value}
            with patch.object(probe.parent,"mesh_receipt",side_effect=receipt),patch.object(probe,"mesh_field_arrays",side_effect=arrays):
                head=probe.HeadCopy(world.cap,world.bpy,np,out=Path(directory))
                with self.assertRaisesRegex(RuntimeError,"Unchanged owned source evaluation"):head.build()
                self.assertEqual(head.proof["stage"],"unchanged_copy_mismatch")
                self.assertIs(head.proof["baseline_copy_bit_exact"],False)
                self.assertTrue(head.proof["evaluation_matrix_equal"])
                self.assertIn("owned_reference_geometry",head.proof)
                saved=json.loads((Path(directory)/"DERIVATION_PROOF.json").read_text())
                diagnostic=saved["baseline_diagnostics"]
                self.assertEqual(diagnostic["changed_raw_paths"],["uv/0/NativeUV"])
                before={p.name:probe.file_sha(p) for p in Path(directory).iterdir()}
                self.assertTrue(head.close()["complete"])
                self.assertEqual(set(world.meshes),protected)
                self.assertEqual({p.name:probe.file_sha(p) for p in Path(directory).iterdir()},before)


class PreparedMeshTests(unittest.TestCase):
    """Actual typed readers over named RNA collections; never Blender evaluation."""
    def native(self):
        from test_variant_field_probe import mesh,Collection
        native=mesh()
        class Layers(list):active_index=0
        class UV:
            def __init__(self,value):
                self.vector=value
                self.bl_rna=NS(properties=[Property("vector","FLOAT",array=True,length=2)])
            @property
            def uv(self):return self.vector
        values=Collection(UV(value) for value in ((.1,.2),(.3,.4),(.5,.6)))
        native.uv_layers=Layers([NS(name=probe.HEAD_UV,active_render=True,active_clone=False,data=values)])
        native.attributes.append(NS(name=probe.HEAD_UV,data_type="FLOAT2",domain="CORNER",data=values))
        native.as_pointer=lambda:73
        return native

    def shader(self):
        material,_=explicit_uv_material()
        return dict(verified=True,generated_dependency=False,uv_map=probe.HEAD_UV,
            materials=[probe.prove_head_uv_material(material)])

    def inspect(self,state,native,directory,*,shader=None,guard=lambda:None,label="prepared_candidate_1"):
        return probe.inspect_prepared_mesh(state,native,np,Path(directory),label,
            shader_proof=self.shader() if shader is None else shader,source_guard=guard)

    def test_prepared_artifact_freezes_independent_typed_arrays_and_refuses_overwrite(self):
        native=self.native()
        with tempfile.TemporaryDirectory() as directory:
            state=probe.capture_prepared_mesh(native,np,directory,"candidate")
            record=json.loads((Path(directory)/state["artifact"]["file"]).read_text())
            self.assertEqual(record["receipt"],json.loads(json.dumps(state["receipt"])))
            self.assertEqual(record["uv_bindings"],probe.uv_bindings(native))
            self.assertEqual(record["archive_sha256"],probe.file_sha(Path(directory)/record["archive"]))
            with np.load(Path(directory)/record["archive"],allow_pickle=False) as raw:
                for field,key in record["arrays"].items():
                    self.assertEqual(raw[key].dtype,state["fields"][field].dtype)
                    self.assertEqual(raw[key].tobytes(),state["fields"][field].tobytes())
                    self.assertFalse(state["fields"][field].flags.writeable)
            frozen={key:value.tobytes() for key,value in state["fields"].items()}
            native.vertices[0].co=(3.,2.,1.)
            self.assertEqual({key:value.tobytes() for key,value in state["fields"].items()},frozen)
            before={p.name:probe.file_sha(p) for p in Path(directory).iterdir()}
            with self.assertRaises(FileExistsError):probe.capture_prepared_mesh(native,np,directory,"candidate")
            self.assertEqual({p.name:probe.file_sha(p) for p in Path(directory).iterdir()},before)
        with patch.object(probe.parent,"mesh_receipt",side_effect=AssertionError("Invalid label must precede reads")):
            with self.assertRaises(ValueError):probe.capture_prepared_mesh(native,np,"unused","../candidate")

    def test_only_finite_auto_texspace_scalars_are_advisory_after_paired_evidence_is_retained(self):
        for changed_count in (1,6):
            with self.subTest(changed_count=changed_count),tempfile.TemporaryDirectory() as directory:
                native=self.native();state=probe.capture_prepared_mesh(native,np,directory,"candidate")
                unchanged=self.inspect(state,native,directory)
                self.assertFalse(unchanged["changed"] or unchanged["metadata_advisory"])
                self.assertTrue(unchanged["typed_fields_exact"])
                native.texspace_location=(.25,0.,0.) if changed_count==1 else (.25,.5,.75)
                if changed_count==6:native.texspace_size=(1.25,1.5,1.75)
                baseline=copy.deepcopy(state["receipt"])
                result=self.inspect(state,native,directory)
                self.assertTrue(result["metadata_advisory"] and result["typed_fields_exact"])
                self.assertTrue(result["exact_uv_bindings"] and result["source_exact"] and result["live_explicit_uv_shader"])
                self.assertFalse(result["quality_equivalence_verified"])
                self.assertEqual(len(result["changed_paths"]),changed_count)
                self.assertEqual(state["receipt"],baseline)
                diagnostic=json.loads((Path(directory)/result["diagnostic"]["file"]).read_text())
                self.assertEqual(diagnostic["reference_fields_source"],"frozen_prepared_fields")
                self.assertEqual(diagnostic["changed_raw_fields"],[])
                self.assertIsNone(diagnostic["archive"])
                self.assertEqual(diagnostic["initial_reference_receipt"],json.loads(json.dumps(baseline)))
                self.assertEqual(diagnostic["initial_copied_receipt"],json.loads(json.dumps(probe.parent.mesh_receipt(native,np))))
                saved=json.loads((Path(directory)/"prepared_candidate_1_observation.json").read_text())
                self.assertEqual(saved,result)

    def test_position_normal_uv_attribute_and_topology_drift_retain_exact_failed_raw_pairs(self):
        changes={
            "vertices":lambda m:setattr(m.vertices[0],"co",(0.,0.,.125)),
            "corner_normals":lambda m:setattr(m.corner_normals[0],"vector",(0.,.125,1.)),
            "uv/0/"+probe.HEAD_UV:lambda m:setattr(m.uv_layers[0].data[0],"vector",(.125,.2)),
            "attributes/sprite_team/value":lambda m:setattr(m.attributes[0].data[0],"value",.5),
            "polygons/material_index":lambda m:setattr(m.polygons[0],"material_index",1),
            "edges":lambda m:m.edges.append(NS(vertices=(1,2))),
        }
        for field,change in changes.items():
            with self.subTest(field=field),tempfile.TemporaryDirectory() as directory:
                native=self.native();state=probe.capture_prepared_mesh(native,np,directory,"candidate")
                expected=state["fields"][field].tobytes();change(native)
                with self.assertRaisesRegex(RuntimeError,"Prepared head typed/binding/source/shader guard"):
                    self.inspect(state,native,directory)
                report=json.loads((Path(directory)/"prepared_candidate_1_observation.json").read_text())
                self.assertFalse(report["metadata_advisory"] or report["typed_fields_exact"])
                diagnostic=json.loads((Path(directory)/report["diagnostic"]["file"]).read_text())
                row=next(row for row in diagnostic["changed_raw_fields"] if row["path"]==field)
                with np.load(Path(directory)/diagnostic["archive"],allow_pickle=False) as raw:
                    self.assertEqual(raw[row["before_array"]].tobytes(),expected)
                    self.assertEqual(raw[row["after_array"]].tobytes(),probe.mesh_field_arrays(native,np)[field].tobytes())

    def test_exact_uv_index_render_and_clone_bindings_remain_required(self):
        for name in ("active_index","active_render","active_clone"):
            with self.subTest(name=name),tempfile.TemporaryDirectory() as directory:
                native=self.native();state=probe.capture_prepared_mesh(native,np,directory,"candidate")
                if name=="active_index":native.uv_layers.active_index=1
                else:setattr(native.uv_layers[0],name,not getattr(native.uv_layers[0],name))
                with self.assertRaisesRegex(RuntimeError,"Prepared head typed/binding/source/shader guard"):
                    self.inspect(state,native,directory)
                report=json.loads((Path(directory)/"prepared_candidate_1_observation.json").read_text())
                self.assertFalse(report["exact_uv_bindings"] or report["metadata_advisory"])
                self.assertTrue(report["typed_fields_exact"])
                self.assertTrue((Path(directory)/report["diagnostic"]["file"]).is_file())

    def test_auto_other_metadata_and_shader_or_source_failures_are_not_advisory(self):
        def bad_source():raise RuntimeError("fake original source changed")
        cases=(
            ("manual texspace",lambda m:setattr(m,"use_auto_texspace",False),None,lambda:None),
            ("normal domain",lambda m:setattr(m,"normals_domain","POINT"),None,lambda:None),
            ("generated",lambda m:None,dict(self.shader(),generated_dependency=True),lambda:None),
            ("unverified",lambda m:None,dict(self.shader(),verified=False),lambda:None),
            ("wrong UV",lambda m:None,dict(self.shader(),uv_map="OtherUV"),lambda:None),
            ("missing materials",lambda m:None,dict(self.shader(),materials=[]),lambda:None),
            ("source changed",lambda m:None,None,bad_source),
        )
        for name,change,shader,guard in cases:
            with self.subTest(name=name),tempfile.TemporaryDirectory() as directory:
                native=self.native();state=probe.capture_prepared_mesh(native,np,directory,"candidate")
                native.texspace_location=(.25,.5,.75);change(native)
                with self.assertRaisesRegex(RuntimeError,"Prepared head typed/binding/source/shader guard"):
                    self.inspect(state,native,directory,shader=shader,guard=guard)
                report=json.loads((Path(directory)/"prepared_candidate_1_observation.json").read_text())
                self.assertFalse(report["metadata_advisory"])
                self.assertTrue((Path(directory)/report["diagnostic"]["file"]).is_file())
                if name=="source changed":
                    self.assertFalse(report["source_exact"])
                    self.assertIn("fake original source changed",report["source_error"])

    def test_inspection_labels_are_bounded_before_reads_even_for_unchanged_fields(self):
        native=self.native()
        with tempfile.TemporaryDirectory() as directory:
            state=probe.capture_prepared_mesh(native,np,directory,"candidate")
            for label in ("../escape","prepared_candidate_0","prepared_candidate_17","prepared_candidate_True"):
                with self.subTest(label=label),patch.object(probe.parent,"mesh_receipt",side_effect=AssertionError("Invalid label must precede RNA reads")):
                    with self.assertRaises(ValueError):self.inspect(state,native,directory,label=label)

    def test_live_material_reproof_refuses_even_a_supported_graph_constant_change(self):
        material,nodes=explicit_uv_material()
        head=probe.ExperimentalHeadCopy.__new__(probe.ExperimentalHeadCopy)
        head.materials=(material,)
        head.shader_proof=dict(verified=True,generated_dependency=False,uv_map=probe.HEAD_UV,
            materials=[probe.prove_head_uv_material(material)])
        self.assertEqual(head.current_shader_proof(),head.shader_proof)
        nodes.bsdf.inputs["Roughness"].default_value=.75
        self.assertFalse(head.current_shader_proof()["verified"])
        with tempfile.TemporaryDirectory() as directory:
            native=self.native();state=probe.capture_prepared_mesh(native,np,directory,"candidate")
            native.texspace_location=(.25,.5,.75)
            with self.assertRaisesRegex(RuntimeError,"Prepared head typed/binding/source/shader guard"):
                self.inspect(state,native,directory,shader=head.current_shader_proof())
            report=json.loads((Path(directory)/"prepared_candidate_1_observation.json").read_text())
            self.assertFalse(report["metadata_advisory"] or report["live_explicit_uv_shader"])

    def test_nonfinite_or_malformed_texspace_never_receives_advisory_admission(self):
        for value in ((float("nan"),0.,0.),(float("inf"),0.,0.),(True,0.,0.),(.5,.5)):
            with self.subTest(value=value),tempfile.TemporaryDirectory() as directory:
                native=self.native();state=probe.capture_prepared_mesh(native,np,directory,"candidate")
                native.texspace_location=value
                with self.assertRaises((RuntimeError,ValueError)):
                    self.inspect(state,native,directory)
                observation=Path(directory)/"prepared_candidate_1_observation.json"
                if observation.exists():self.assertFalse(json.loads(observation.read_text())["metadata_advisory"])
                self.assertTrue((Path(directory)/state["artifact"]["file"]).is_file())

    def test_adapter_observation_cache_does_not_replace_frozen_evidence_or_admit_later_raw_changes(self):
        native=self.native();shader=self.shader();source_calls=[]
        with tempfile.TemporaryDirectory() as directory:
            state=probe.capture_prepared_mesh(native,np,directory,"candidate")
            frozen=copy.deepcopy(state["receipt"])
            adapter=probe.HeadLODAdapter.__new__(probe.HeadLODAdapter)
            adapter.head=NS(shader_proof=shader,current_shader_proof=lambda:shader,
                assert_source=lambda:source_calls.append("source_guard"))
            adapter.targets=[dict(object=NS(data=native))];adapter.mesh=native;adapter.np=np;adapter.out=Path(directory)
            adapter.prepared_states={73:state};adapter.last_mesh_receipts={73:copy.deepcopy(frozen)}
            adapter.mesh_observations=[];adapter.inspection_counts={}
            native.texspace_location=(.25,.5,.75)
            adapter.inspect_active_meshes()
            self.assertEqual(len(adapter.mesh_observations),1)
            self.assertTrue(adapter.mesh_observations[0]["metadata_advisory"])
            self.assertEqual(state["receipt"],frozen)
            self.assertNotEqual(adapter.last_mesh_receipts[73],frozen)
            files={p.name:probe.file_sha(p) for p in Path(directory).iterdir()}
            adapter.inspect_active_meshes()
            self.assertEqual(len(adapter.mesh_observations),1)
            self.assertEqual({p.name:probe.file_sha(p) for p in Path(directory).iterdir()},files)
            self.assertGreaterEqual(len(source_calls),2)
            native.vertices[0].co=(.125,0.,0.)
            with self.assertRaisesRegex(RuntimeError,"Prepared head typed/binding/source/shader guard"):
                adapter.inspect_active_meshes()
            failed=json.loads((Path(directory)/"prepared_candidate_2_observation.json").read_text())
            self.assertFalse(failed["metadata_advisory"] or failed["typed_fields_exact"])
            self.assertEqual(state["receipt"],frozen)
            self.assertTrue((Path(directory)/failed["diagnostic"]["archive"]).is_file())

    def test_cheap_binding_uses_actual_inspector_after_only_owned_object_update_and_cleans_all_paths(self):
        for mode in ("unchanged","metadata","raw","create_failure","link_failure","update_failure"):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as directory:
                world=World("link" if mode=="link_failure" else None);native=self.native()
                native.users=0;native.use_fake_user=False
                protected=set(world.objects);source_calls=[];stages=[];created=[]
                def create(name,mesh):
                    if mode=="create_failure":raise RuntimeError("fake owned object creation failure")
                    self.assertIs(mesh,native)
                    obj=Object(world,mesh,name=name);created.append(obj);return obj
                world.objects.new=create
                head=NS(candidate=native,cap=world.cap,assert_source=lambda:source_calls.append("source_guard"),
                    current_shader_proof=self.shader)
                update=world.bpy.context.view_layer.update
                def actual_update():
                    obj=created[0]
                    self.assertEqual(world.collection.objects.members,[obj])
                    self.assertTrue(obj.hide_render)
                    self.assertFalse(obj.hide_viewport or obj.hidden)
                    np.testing.assert_array_equal(obj.matrix_world,world.baseline.matrix_world)
                    if mode=="update_failure":raise RuntimeError("fake view-layer update failure")
                    update()
                    if mode=="metadata":native.texspace_location=(.25,.5,.75)
                    if mode=="raw":native.vertices[0].co=(.125,0.,0.)
                world.bpy.context.view_layer.update=actual_update
                with patch.object(probe,"inspect_prepared_mesh",wraps=probe.inspect_prepared_mesh) as inspect:
                    result=probe.probe_candidate_binding(head,world.bpy,np,Path(directory),
                        lambda name,**fields:stages.append((name,fields)))
                self.assertEqual(result["complete"],mode in ("unchanged","metadata"))
                self.assertTrue(result["cleanup"]["complete"])
                self.assertEqual(set(world.objects),protected)
                self.assertEqual(world.collection.objects.members,[])
                self.assertEqual(native.users,0)
                self.assertTrue(source_calls)
                self.assertTrue((Path(directory)/result["prepared_artifact"]).is_file())
                self.assertIn("no bounds read, Mesh.update or rendering",result["operations"])
                self.assertEqual(inspect.call_count,1 if mode in ("unchanged","metadata","raw") else 0)
                if inspect.called:
                    self.assertIs(inspect.call_args.args[1],native)
                    self.assertEqual(inspect.call_args.args[4],"prepared_candidate_1")
                if mode in ("unchanged","metadata"):
                    self.assertEqual(result["observation"]["metadata_advisory"],mode=="metadata")
                    self.assertEqual(stages[-1][0],"after_owned_candidate_binding_update")
                if mode=="raw":
                    failed=json.loads((Path(directory)/"prepared_candidate_1_observation.json").read_text())
                    self.assertFalse(failed["metadata_advisory"])

    def test_cheap_binding_refuses_used_mesh_and_preserves_protected_or_foreign_user_objects(self):
        native=self.native();native.users=1
        with patch.object(probe,"capture_prepared_mesh",side_effect=AssertionError("Used candidate must refuse before reads")):
            with self.assertRaisesRegex(RuntimeError,"unused owned candidate"):
                probe.probe_candidate_binding(NS(candidate=native),object(),np,"unused",lambda *a,**k:None)
        for mode in ("protected_alias","foreign_collection"):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as directory:
                world=World();native=self.native();native.users=0;native.use_fake_user=False
                original=set(world.objects);created=[]
                def create(name,mesh):
                    if mode=="protected_alias":return world.source
                    obj=Object(world,mesh,name=name);created.append(obj);return obj
                world.objects.new=create
                def update():
                    created[0].users_collection.append(object())
                    raise RuntimeError("fake foreign collection prevents automatic removal")
                world.bpy.context.view_layer.update=update
                head=NS(candidate=native,cap=world.cap,assert_source=lambda:None,current_shader_proof=self.shader)
                result=probe.probe_candidate_binding(head,world.bpy,np,Path(directory),lambda *a,**k:None)
                self.assertFalse(result["complete"] or result["cleanup"]["complete"])
                self.assertTrue(original<=set(world.objects))
                if created:self.assertIn(created[0],world.objects)


class ExperimentalAdmissionTests(unittest.TestCase):
    def admit(self,reference,copied,diagnostics,shader,**flags):
        options=dict(matrix_exact=True,world_points_exact=True,uv_binding_exact=True,shader_proof=shader)
        options.update(flags)
        return probe.experimental_copy_preconditions(reference,copied,diagnostics,**options)

    def test_exact_observed_exception_is_experimental_and_stays_explicitly_non_bit_exact(self):
        inputs=experimental_exception();before=copy.deepcopy(inputs)
        result=self.admit(*inputs)
        self.assertTrue(result["experimental_admission"])
        self.assertIs(result["baseline_copy_bit_exact"],False)
        self.assertIs(result["copy_identity_qualified"],False)
        self.assertIs(result["quality_equivalence_verified"],False)
        self.assertIn("not an isolated LOD",result["effect_scope"])
        self.assertEqual(inputs,before)
        json.dumps(result,allow_nan=False)

    def test_geometry_normals_uv_binding_auto_texspace_and_identity_flags_are_not_relaxed(self):
        mutations=[lambda r,c,d,s:c["vertices"].update(sha256="d"*64),
            lambda r,c,d,s:c["corner_normals"].update(sha256="d"*64),
            lambda r,c,d,s:c["polygons"]["material_index"].update(sha256="d"*64),
            lambda r,c,d,s:c["triangles"].update(count=72727),
            lambda r,c,d,s:c["uv_layers"].__setitem__(0,["OtherUV",True]),
            lambda r,c,d,s:c["settings"].update(use_auto_texspace=False),
            lambda r,c,d,s:c["attributes"]["Fitted_armor_lamellae"].update(domain="POINT")]
        for index,mutate in enumerate(mutations):
            inputs=experimental_exception();mutate(*inputs)
            with self.subTest(index=index),self.assertRaises((RuntimeError,ValueError)):self.admit(*inputs)
        for key in ("matrix_exact","world_points_exact","uv_binding_exact"):
            for value in (False,1,None):
                with self.subTest(key=key,value=value),self.assertRaises((RuntimeError,ValueError)):
                    self.admit(*experimental_exception(),**{key:value})

    def test_one_ulp_admission_varies_counts_positions_and_absolute_magnitude_without_sample_specific_ceilings(self):
        size=290912
        values=np.array([np.nextafter(np.float32(.125),np.float32(0)),.5,
            np.nextafter(np.float32(2),np.float32(0)),32.,1e-8],np.float32)
        for count in (0,1,16,126,size):
            with self.subTest(count=count):
                reference,copied,diagnostics,shader=experimental_exception()
                before=np.resize(values,size).reshape(145456,2)
                after=before.copy()
                indices=np.linspace(0,size-1,count,dtype=np.int64) if count else np.empty(0,np.int64)
                after.ravel()[indices]=np.nextafter(after.ravel()[indices],np.float32(np.inf))
                stats=probe.array_pair_stats(before,after,np)
                self.assertEqual(stats["value_changes"],count)
                self.assertEqual(stats["maximum_finite_ulp"],1 if count else 0)
                reference["attributes"]["Fitted_armor_lamellae"]["fields"]["vector"]["sha256"]=stats["before"]["sha256"]
                copied["attributes"]["Fitted_armor_lamellae"]["fields"]["vector"]["sha256"]=stats["after"]["sha256"]
                diagnostics["changed_raw_fields"]=[dict(copy.deepcopy(stats),path=path) for path in
                    ("attributes/Fitted_armor_lamellae/vector","uv/0/Fitted_armor_lamellae")] if count else []
                diagnostics["changed_receipt_fields"]=probe.receipt_differences(reference,copied)
                result=self.admit(reference,copied,diagnostics,shader)
                self.assertTrue(result["experimental_admission"])
                self.assertIs(result["baseline_copy_bit_exact"],False)
                self.assertIs(result["copy_identity_qualified"],False)
                self.assertIn("experimental admission",result["uv_roundoff_threshold"])
                self.assertIn("not a library guarantee",result["uv_roundoff_threshold"])
                if count:
                    self.assertEqual(result["uv_roundoff"][0]["value_changes"],count)
                    self.assertEqual(result["uv_roundoff"][0]["maximum_absolute"],stats["maximum_absolute"])
        self.assertGreater(stats["maximum_absolute"],7.450580596923828e-9)

    def test_any_two_ulp_value_is_refused_even_amid_a_full_field_of_single_ulp_changes(self):
        reference,copied,diagnostics,shader=experimental_exception()
        before=np.ones((145456,2),np.float32)
        after=np.nextafter(before,np.float32(np.inf))
        after[-1,-1]=np.nextafter(after[-1,-1],np.float32(np.inf))
        stats=probe.array_pair_stats(before,after,np)
        self.assertEqual(stats["maximum_finite_ulp"],2)
        for record,side in ((reference,"before"),(copied,"after")):
            record["attributes"]["Fitted_armor_lamellae"]["fields"]["vector"]["sha256"]=stats[side]["sha256"]
        diagnostics["changed_raw_fields"]=[dict(copy.deepcopy(stats),path=path) for path in
            ("attributes/Fitted_armor_lamellae/vector","uv/0/Fitted_armor_lamellae")]
        with self.assertRaisesRegex(RuntimeError,"ULP"):
            self.admit(reference,copied,diagnostics,shader)

    def test_layout_finiteness_hashes_and_one_ulp_threshold_are_still_strict(self):
        changes=[("value_changes",290913),("byte_changes",1163649),("finite_pairs",290911),
            ("nonfinite_pattern_changes",1),("maximum_finite_ulp",2),("same_layout",False),
            ("maximum_absolute",float("nan"))]
        for key,value in changes:
            inputs=experimental_exception();inputs[2]["changed_raw_fields"][0][key]=value
            with self.subTest(key=key),self.assertRaises((RuntimeError,ValueError)):self.admit(*inputs)
        for key,value in (("shape",[145455,2]),("dtype","float64"),("sha256","f"*64)):
            inputs=experimental_exception();inputs[2]["changed_raw_fields"][0]["after"][key]=value
            with self.subTest(key=key),self.assertRaises((RuntimeError,ValueError)):self.admit(*inputs)
        for change in (lambda rows:rows.pop(),lambda rows:rows.append(copy.deepcopy(rows[0])),
                lambda rows:rows[0].update(path="corner_normals")):
            inputs=experimental_exception();change(inputs[2]["changed_raw_fields"])
            with self.assertRaises((RuntimeError,ValueError)):self.admit(*inputs)

    def test_missing_or_generated_shader_proof_is_not_admitted(self):
        mutations=[lambda shader:shader.update(verified=False),lambda shader:shader.update(generated_dependency=True),
            lambda shader:shader.update(uv_map="OtherUV"),lambda shader:shader.update(materials=[]),
            lambda shader:shader["materials"][0].update(verified=False),
            lambda shader:shader["materials"][0].update(generated_dependency=True)]
        for index,mutate in enumerate(mutations):
            inputs=experimental_exception();mutate(inputs[3])
            with self.subTest(index=index),self.assertRaises((RuntimeError,ValueError)):self.admit(*inputs)

    def test_actual_leaf_r91_multiply_uv_route_is_proven_without_source_writes(self):
        material,nodes=explicit_uv_material()
        links=list(material.node_tree.links)
        result=probe.prove_head_uv_material(material)
        self.assertIs(result["verified"],True)
        self.assertIs(result["generated_dependency"],False)
        self.assertEqual(result["uv_map"],"Fitted_armor_lamellae")
        self.assertEqual(material.node_tree.links,links)
        self.assertEqual(nodes.multiply.operation,"MULTIPLY")

    def test_leaf_graph_refuses_generated_procedural_group_unbound_uv_dynamic_math_and_nonfinite_values(self):
        mutations=[lambda m,n:m.node_tree.nodes.append(graph_node("TEX_COORD","Generated coordinates")),
            lambda m,n:m.node_tree.nodes.append(graph_node("TEX_NOISE","Implicit Generated noise")),
            lambda m,n:m.node_tree.nodes.append(graph_node("GROUP","Uninspected group")),
            lambda m,n:setattr(n.uv,"uv_map","OtherUV"),
            lambda m,n:setattr(n.uv,"from_instancer",True),
            lambda m,n:setattr(n.multiply,"operation","SINE"),
            lambda m,n:setattr(n.multiply.inputs[1],"default_value",(float("nan"),1.,1.)),
            lambda m,n:n.link(n.uv,"UV",n.multiply,1),
            lambda m,n:(n.images[0].inputs[0].links.clear(),setattr(n.images[0].inputs[0],"is_linked",False))]
        for index,mutate in enumerate(mutations):
            material,nodes=explicit_uv_material();mutate(material,nodes)
            with self.subTest(index=index),self.assertRaises((RuntimeError,ValueError)):
                probe.prove_head_uv_material(material)


class EntryTests(unittest.TestCase):
    def test_import_never_reaches_blender_numpy_mathutils_or_native_allocator(self):
        script = """import importlib.abc,importlib.util,sys
class Refuse(importlib.abc.MetaPathFinder):
 def find_spec(self,name,path=None,target=None):
  if name.split('.')[0] in ('bpy','numpy','mathutils','allocator_cache'):
   raise AssertionError('Cold import crossed native boundary: '+name)
sys.meta_path.insert(0,Refuse())
spec=importlib.util.spec_from_file_location('head_lod_cold',sys.argv[1])
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
"""
        result = subprocess.run([sys.executable, "-B", "-c", script, str(Path(probe.__file__))],
            capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)

    def test_main_delegates_exact_fixed_pose_four_hidden_horse_contexts_without_global_mutation(self):
        argv = ["head-lod", "--", "--start-token", "START", "--out", "OUT", "--scratch", "SCRATCH",
            "--cache", "CACHE", "--source-ref", "f"*40]
        old = (probe.parent.CASES, probe.parent.FACES, probe.parent.TARGET)
        with patch.object(sys, "argv", argv), patch.object(probe.parent, "run_probe", return_value="finished") as run:
            self.assertEqual(probe.main(), "finished")
            self.assertIs(sys.argv, argv)
        self.assertEqual((probe.parent.CASES, probe.parent.FACES, probe.parent.TARGET), old)
        options = run.call_args.kwargs
        self.assertEqual(options["cases"], ("horse_Bay",))
        self.assertEqual(options["faces"], (0, 2, 4, 6))
        self.assertEqual(options["target"], "Cataphract_R9_Joined_Poll_Face_Armor")
        self.assertEqual(options["experiment"], "derived-head-lod")
        self.assertIn(Path(probe.__file__), options["extra_sources"])
        self.assertTrue(callable(options["adapter_factory"]))

    def test_main_source_stack_flag_uses_only_append_fixture(self):
        argv=["head","--","--start-token","START","--out","OUT","--scratch","SCRATCH",
            "--cache","CACHE","--source-ref","f"*40,"--source-stack-only"]
        with patch.object(sys,"argv",argv),patch.object(probe,"source_stack_probe",return_value="stack") as fixture, \
                patch.object(probe.parent,"run_probe",side_effect=AssertionError("Full constructor forbidden")):
            self.assertEqual(probe.main(),"stack")
        self.assertTrue(fixture.call_args.args[0].source_stack_only)

    def test_main_source_copy_flag_uses_only_evaluated_copy_fixture(self):
        argv=["head","--","--start-token","START","--out","OUT","--scratch","SCRATCH",
            "--cache","CACHE","--source-ref","f"*40,"--source-copy-only"]
        with patch.object(sys,"argv",argv),patch.object(probe,"source_stack_probe",return_value="copy") as fixture, \
                patch.object(probe.parent,"run_probe",side_effect=AssertionError("Full Capture forbidden")):
            self.assertEqual(probe.main(),"copy")
        self.assertIs(fixture.call_args.kwargs["evaluate"],True)

    def test_uv_repeat_flag_uses_only_append_loader_and_excludes_old_modes(self):
        common=["head","--","--start-token","START","--out","OUT","--scratch","SCRATCH",
            "--cache","CACHE","--source-ref","f"*40,"--source-uv-repeat-only"]
        with patch.object(sys,"argv",common),patch.object(probe,"source_stack_probe",return_value="uv") as fixture, \
                patch.object(probe.parent,"run_probe",side_effect=AssertionError("Full Capture forbidden")):
            self.assertEqual(probe.main(),"uv")
        self.assertEqual(fixture.call_args.kwargs,{"uv_repeat":True})
        for other in ("--source-stack-only","--source-copy-only"):
            with self.subTest(other=other),patch.object(sys,"argv",common+[other]),patch.object(sys,"stderr",io.StringIO()), \
                    patch.object(probe,"source_stack_probe") as fixture,patch.object(probe.parent,"run_probe") as full:
                with self.assertRaises(SystemExit):probe.main()
                fixture.assert_not_called();full.assert_not_called()

    def test_stack_and_copy_flags_are_mutually_exclusive_before_any_fixture_or_full_loader(self):
        argv=["head","--","--start-token","START","--out","OUT","--scratch","SCRATCH",
            "--cache","CACHE","--source-ref","f"*40,"--source-copy-only","--source-stack-only"]
        with patch.object(sys,"argv",argv),patch.object(sys,"stderr",io.StringIO()), \
                patch.object(probe,"source_stack_probe") as fixture,patch.object(probe.parent,"run_probe") as full:
            with self.assertRaises(SystemExit) as error:probe.main()
        self.assertEqual(error.exception.code,2)
        fixture.assert_not_called();full.assert_not_called()

    def test_inherited_controller_still_has_original_repeat_lod_repeat_original_and_failure_restore(self):
        from test_variant_field_probe import Adapter
        for failed_render in (None, 3):
            adapter = Adapter()
            adapter.fail = failed_render
            with self.subTest(failed_render=failed_render), tempfile.TemporaryDirectory() as directory:
                result = probe.parent.VariantFieldExperiment(adapter, directory, lambda *a, **k: None).run()
                expected = 5 if failed_render is None else 2
                self.assertEqual(len(result["passes"]), expected)
                self.assertEqual(result["complete"], failed_render is None)
                self.assertFalse(adapter.candidate)
                self.assertEqual(adapter.closed, 1)
                self.assertEqual([row["candidate"] for row in result["passes"]], [False, False, True, True, False][:expected])
                self.assertFalse(result["quality_equivalence_verified"] or result["promoted"] or result["complete_bank"])


class StackID:
    def __init__(self, pointer, **fields): self.pointer=pointer;self.__dict__.update(fields)
    def as_pointer(self): return self.pointer


class CopyFixtureTests(unittest.TestCase):
    def test_actual_fixture_uses_one_owned_scene_override_staged_phase96_and_headcopy_then_restores_context(self):
        for failed,binding_failed in ((False,False),(True,False),(False,True)):
            with self.subTest(failed=failed,binding_failed=binding_failed),tempfile.TemporaryDirectory() as directory:
                world=World();events=[];original_scene=object()
                owned_scene=NS(view_layers=[object()],collection=world.collection,
                    frame_set=lambda frame:events.append(("frame",frame)))
                context=NS(scene=original_scene)
                class Override:
                    def __enter__(self):events.append("enter_override");context.scene=owned_scene
                    def __exit__(self,*error):events.append("exit_override");context.scene=original_scene
                def override(*,scene,view_layer):
                    self.assertIs(scene,owned_scene);self.assertIs(view_layer,owned_scene.view_layers[0])
                    return Override()
                context.temp_override=override
                bpy=NS(types=NS(Object=Object),context=context,data=NS(scenes=NS(new=lambda name:owned_scene)))
                def snapshot(cap,frame):
                    self.assertIs(context.scene,owned_scene)
                    self.assertEqual(set(cap.sources),{probe.TARGET})
                    self.assertIs(cap.sources[probe.TARGET],world.source)
                    self.assertEqual(owned_scene.collection.objects.members,[world.source])
                    self.assertEqual(cap.cases,{})
                    self.assertEqual(frame,96);cap.session.update(frame)
                    cap.clones[probe.TARGET]=world.baseline
                    cap.triangles={probe.TARGET:Count(72728)}
                    events.append("staged_snapshot")
                class Head:
                    def __init__(self,cap,actual_bpy,numpy,*,out):
                        if context.scene is not owned_scene:raise AssertionError("HeadCopy must use owned override")
                        if actual_bpy is not bpy or numpy is not np:raise AssertionError("Actual helper arguments changed")
                        self.proof=dict(stage="baseline_mismatch" if failed else "candidate_qualified",
                            candidate_vertices=100,candidate_triangles=200,
                            baseline_copy_bit_exact=False,copy_identity_qualified=False)
                        events.append("HeadCopy")
                    def build(self):
                        events.append("head_build")
                        if failed:raise RuntimeError("fake full native field baseline mismatch")
                        return object(),self.proof
                    def close(self):
                        if context.scene is not owned_scene:raise AssertionError("HeadCopy close must use owned override")
                        events.append("head_close");return dict(complete=True)
                staged=NS(StagedNativeCapture=NS(snapshot=snapshot),_world_geometry=object())
                def binding(head,actual_bpy,numpy,out,stages):
                    self.assertIs(context.scene,owned_scene)
                    self.assertIs(actual_bpy,bpy);self.assertIs(numpy,np)
                    events.append("binding_probe")
                    return dict(complete=not binding_failed,render_attempts=0)
                with patch.dict(sys.modules,{"snapshot":staged}),patch.object(probe,"ExperimentalHeadCopy",Head), \
                        patch.object(probe,"probe_candidate_binding",side_effect=binding) as bind:
                    result=probe.run_copy_fixture(world.source,bpy,np,Path(directory),lambda *args,**kwargs:None,
                        appended_ids=(world.source,world.material))
                self.assertEqual(result["complete"],not failed and not binding_failed)
                self.assertEqual(result["render_attempts"],0)
                self.assertEqual(result["phase"],96)
                self.assertIn("no production Session",result["scope"])
                self.assertIs(context.scene,original_scene)
                self.assertEqual(events.count("head_close"),1)
                self.assertLess(events.index("staged_snapshot"),events.index("HeadCopy"))
                self.assertEqual(events[-1],"exit_override")
                self.assertTrue(result["cleanup"]["complete"])
                if failed:self.assertEqual(result["derivation"]["stage"],"baseline_mismatch")
                elif binding_failed:self.assertTrue(any("binding inspection failed" in error for error in result["errors"]))
                else:
                    self.assertIs(result["baseline_copy_bit_exact"],False)
                    self.assertIs(result["copy_identity_qualified"],False)
                self.assertEqual(bind.call_count,0 if failed else 1)
                if not failed:self.assertLess(events.index("binding_probe"),events.index("head_close"))

    def test_linked_or_missing_target_closure_refuses_before_creating_scene(self):
        for linked in (False,True):
            world=World()
            if linked:world.source.users_collection=[object()]
            def no_scene(name):raise AssertionError("Invalid closure must refuse before scene creation")
            bpy=NS(types=NS(Object=Object),data=NS(scenes=NS(new=no_scene)))
            result=probe.run_copy_fixture(world.source,bpy,np,Path("unused"),lambda *a,**k:None,
                appended_ids=(world.source,) if linked else ())
            self.assertFalse(result["complete"])
            self.assertTrue(any("unlinked" in error for error in result["errors"]))


class StackFixtureTests(unittest.TestCase):
    def fixture(self, directory, *, token_budget=2*2**30, actual_budget=None, mode="eligible"):
        root=Path(directory)
        options=NS(out=root/"out",scratch=root/"scratch",cache=root/"cache",source_ref="f"*40,start_token=root/"START")
        options.start_token.write_text(json.dumps(dict(jobCommitLimitBytes=token_budget)))
        events=[];protected=StackID(1);base=source_object()
        material=StackID(504,name="Native source material")
        mesh=StackID(502,vertices=Count(100),loop_triangles=Count(200),shape_keys=None,
            uv_layers=[NS(name="NativeUV")],calc_loop_triangles=lambda:events.append("triangles"))
        target=StackID(501,**vars(base));target.data=mesh;target.users_collection=[]
        target.material_slots=[NS(material=material)]
        rig=StackID(503);target.modifiers[0].object=rig
        if mode=="unsupported":target.modifiers[1].subdivision_type="CATMULL_CLARK"
        main={protected:set()}
        def user_map(): events.append("user_map");return {key:set(users) for key,users in main.items()}
        def remove(*,ids):
            events.append("batch_remove")
            if protected in ids:raise AssertionError("Protected Main ID deletion")
            for key in ids:del main[key]
        class Library:
            def __enter__(self):
                events.append("append_enter")
                self.requested=NS(objects=[])
                return NS(objects=[] if mode=="missing" else [probe.TARGET]),self.requested
            def __exit__(self, error_type, error, tb):
                if error_type is not None:return False
                if self.requested.objects!=[probe.TARGET]:raise AssertionError("Only exact head may be requested")
                main.update({target:set(),mesh:{target},rig:{target},material:{mesh}})
                if mode=="external":main[mesh].add(protected)
                self.requested.objects=[target]
                events.append("append_exit")
                if mode=="partial":raise RuntimeError("fake partial append failure")
        def load(path,*,link):
            if link is not False:raise AssertionError("Saved source fixture must append, not link")
            events.append("libraries_load");return Library()
        bpy=NS(data=NS(user_map=user_map,batch_remove=remove,libraries=NS(load=load)))
        class Stages:
            def __init__(self,path,sample):events.append("stage_construct")
            def __call__(self,name,**metadata):events.append(name)
            def close(self):events.append("stage_close")
            def summary(self):return dict(named_fake_memory_only=True)
        budget=token_budget if actual_budget is None else actual_budget
        hbp=NS(validate_paths=lambda *args:(options.out,options.scratch,options.cache),
            pin_sources=lambda *args,**kwargs:{"runtime/cataphract-fast-export-20261102/head_lod_probe.py":{"sha256":"fake_source_pin"}},
            source_paths=lambda:[Path(probe.__file__)],current_memory_sampler=lambda:(lambda:dict(job_limit_bytes=budget),{}),StageLog=Stages)
        modules={"hybrid_batch_probe":hbp,"material_probe":NS(await_start=lambda token:events.append("START")),"bpy":bpy}
        frozen=probe.parent.ROOT/"art/cataphract/production/full_variants_20261028/inputs.json"
        item=next(row for row in json.loads(frozen.read_text(encoding="utf-8"))["actions"] if row["action"]=="lance_walk")
        return options,events,main,modules,item["sha256"]

    def test_token_and_actual_job_guards_precede_append_or_bpy_access(self):
        cases=[(value,None) for value in (None,False,True,0,-1,2*2**30+1,2.*2**30,"2147483648")]
        cases += [(2*2**30,2*2**30+1),(1,True)]
        for token,actual in cases:
            with self.subTest(token=token,actual=actual),tempfile.TemporaryDirectory() as directory:
                options,events,main,modules,expected=self.fixture(directory,token_budget=token,actual_budget=actual)
                with patch.dict(sys.modules,modules),patch.object(probe,"file_sha",return_value=expected):
                    with self.assertRaisesRegex(RuntimeError,"GiB|cap|integer"):
                        probe.source_stack_probe(options)
                self.assertNotIn("libraries_load",events)
                self.assertNotIn("user_map",events)
                self.assertNotIn("stage_construct",events)

    def test_dirty_unused_hybrid_batch_is_omitted_but_loaded_exact_file_refuses_before_append(self):
        unused={Path(probe.__file__).with_name(name).resolve() for name in ("hybrid_batch.py","render_catalog.py")}
        for active,loaded in ((path,loaded) for path in sorted(unused) for loaded in (False,True)):
            with self.subTest(active=active.name,loaded=loaded),tempfile.TemporaryDirectory() as directory:
                options,events,main,modules,expected=self.fixture(directory)
                hbp=modules["hybrid_batch_probe"]
                hbp.source_paths=lambda:[Path(probe.__file__),*sorted(unused)]
                pinned=[]
                def pin_sources(ref,*,paths):
                    paths=[Path(path).resolve() for path in paths];pinned.extend(paths)
                    if unused.intersection(paths):raise AssertionError("Dirty unused pool/catalog must not be pinned by fixture")
                    return {"runtime/cataphract-fast-export-20261102/head_lod_probe.py":{"sha256":"fake_source_pin"}}
                hbp.pin_sources=pin_sources
                if loaded:modules["fixture_loaded_pool_or_catalog_alias"]=NS(__file__=str(active))
                with patch.dict(sys.modules,modules),patch.object(probe,"file_sha",return_value=expected),patch.object(sys,"stdout",io.StringIO()):
                    if loaded:
                        with self.assertRaisesRegex(RuntimeError,"loaded|exclude|fixture"):
                            probe.source_stack_probe(options)
                        self.assertNotIn("libraries_load",events)
                    else:
                        self.assertTrue(probe.source_stack_probe(options)["complete"])
                        self.assertIn("libraries_load",events)
                        self.assertTrue(pinned)
                        self.assertTrue(unused.isdisjoint(pinned))

    def test_append_only_actual_stack_result_is_distinct_from_eligibility_and_closure_is_removed(self):
        for mode in ("eligible","unsupported"):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as directory:
                options,events,main,modules,expected=self.fixture(directory,mode=mode)
                protected=set(main)
                with patch.dict(sys.modules,modules),patch.object(probe,"file_sha",return_value=expected), \
                        patch.object(sys,"stdout"):
                    result=probe.source_stack_probe(options)
                self.assertTrue(result["complete"])
                self.assertEqual(result["eligible"],mode=="eligible")
                self.assertEqual(result["render_attempts"],0)
                self.assertFalse(result["original_assets_written"] or result["promoted"] or result["quality_equivalence_verified"])
                self.assertEqual(result["raw_saved_mesh"]["vertices"],100)
                self.assertTrue(result["cleanup"]["original_ids_preserved"])
                self.assertEqual(result["cleanup"]["removed_appended_ids"],4)
                self.assertEqual(set(main),protected)
                self.assertLess(events.index("START"),events.index("libraries_load"))
                self.assertEqual(json.loads((options.out/"SOURCE_STACK.json").read_text())["eligible"],mode=="eligible")

    def test_evaluation_fixture_delegates_only_after_start_append_and_cleans_closure_on_success_or_failure(self):
        for failed in (False,True):
            with self.subTest(failed=failed),tempfile.TemporaryDirectory() as directory:
                options,events,main,modules,expected=self.fixture(directory)
                def copy_fixture(target,bpy,numpy,out,stages,*,appended_ids):
                    self.assertLess(events.index("START"),events.index("append_exit"))
                    self.assertIs(target,next(identifier for identifier in main if identifier.as_pointer()==501))
                    self.assertIs(bpy,modules["bpy"]);self.assertIs(numpy,np)
                    self.assertEqual(Path(out),options.out)
                    self.assertTrue(callable(stages))
                    self.assertEqual({item.as_pointer() for item in appended_ids},{501,502,503,504})
                    events.append("copy_fixture")
                    if failed:raise RuntimeError("fake actual HeadCopy fixture gate failure")
                    return dict(complete=True,source_unchanged=True,fixture_only=True,
                        baseline_copy_bit_exact=False,copy_identity_qualified=False)
                with patch.dict(sys.modules,modules),patch.object(probe,"file_sha",return_value=expected), \
                        patch.object(probe,"run_copy_fixture",side_effect=copy_fixture) as run,patch.object(sys,"stdout",io.StringIO()):
                    if failed:
                        with self.assertRaisesRegex(RuntimeError,"fixture incomplete"):
                            probe.source_stack_probe(options,evaluate=True)
                    else:
                        result=probe.source_stack_probe(options,evaluate=True)
                        self.assertTrue(result["complete"])
                run.assert_called_once()
                self.assertLess(events.index("copy_fixture"),events.index("batch_remove"))
                report=json.loads((options.out/"SOURCE_STACK.json").read_text())
                self.assertEqual(report["complete"],not failed)
                self.assertTrue(report["cleanup"]["complete"])
                self.assertEqual(len(main),1)

    def test_uv_repeat_uses_pinned_append_fixture_and_strict_factory_bookends(self):
        # The UV collector/native snapshot is a named boundary here; its actual
        # three-pose orchestration and numeric limits have separate controls.
        for fault in (None,"users","scene","wrapper"):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as directory:
                options,events,main,modules,expected=self.fixture(directory)
                protected=next(iter(main));protected.name="factory scene";protected.users=1
                protected.use_fake_user=False;protected.use_extra_user=False;protected.session_uid=10
                protected.frame_current=1;protected.frame_subframe=0.;protected.frame_start=1;protected.frame_end=250
                protected.camera=protected.world=None;protected.use_nodes=False
                protected.render=NS(engine="BLENDER_EEVEE_NEXT",resolution_x=1920,resolution_y=1080,resolution_percentage=100)
                bpy=modules["bpy"];bpy.context=NS(scene=protected,view_layer=StackID(2));bpy.data.scenes=[protected]
                pinned=[]
                def pin(ref,*,paths):
                    pinned.append(tuple(Path(path).name for path in paths));events.append("pins")
                    return {"runtime/cataphract-fast-export-20261102/head_lod_probe.py":{"sha256":"fake_source_pin"}}
                modules["hybrid_batch_probe"].pin_sources=pin
                def repeat(target,received,np_,out,stages,*,appended_ids,modifier_reader,pair_stats):
                    self.assertIs(received,bpy);self.assertIs(np_,np)
                    self.assertIs(modifier_reader,probe.modifier_state);self.assertIs(pair_stats,probe.array_pair_stats)
                    self.assertEqual({item.as_pointer() for item in appended_ids},{501,502,503,504})
                    self.assertLess(events.index("START"),events.index("append_exit"))
                    events.append("uv_repeat")
                    if fault=="users":protected.users+=1
                    elif fault=="scene":protected.frame_current+=1
                    elif fault=="wrapper":
                        del main[protected];main[StackID(1,**{k:v for k,v in vars(protected).items() if k!="pointer"})]=set()
                    return dict(complete=True,repeat_bit_exact=False,reproduced_full_actor_pattern=True,
                        quality_equivalence_verified=False)
                modules["source_uv_repeat"]=NS(run_fixture=repeat)
                with patch.dict(sys.modules,modules),patch.object(probe,"file_sha",return_value=expected), \
                        patch.object(probe,"run_copy_fixture",side_effect=AssertionError("HeadCopy forbidden")), \
                        patch.object(sys,"stdout",io.StringIO()):
                    if fault:
                        with self.assertRaisesRegex(RuntimeError,"fixture incomplete"):
                            probe.source_stack_probe(options,uv_repeat=True)
                    else:result=probe.source_stack_probe(options,uv_repeat=True)
                self.assertIn("source_uv_repeat.py",pinned[0])
                self.assertLess(events.index("pins"),events.index("START"))
                self.assertLess(events.index("uv_repeat"),events.index("batch_remove"))
                report=json.loads((options.out/"SOURCE_UV_REPEAT.json").read_text())
                self.assertFalse((options.out/"SOURCE_STACK.json").exists())
                self.assertEqual(report["complete"],fault is None)
                if fault:
                    self.assertFalse(report["cleanup"]["complete"])
                    self.assertIn("UV factory original",report["cleanup"]["error"])
                else:
                    self.assertFalse(result["uv_repeat_probe"]["repeat_bit_exact"])
                    self.assertTrue(result["cleanup"]["original_ids_users_and_incoming_refs_exact"])
                    self.assertTrue(result["cleanup"]["original_scene_and_context_exact"])
                    self.assertFalse(result["quality_equivalence_verified"] or result["promoted"])

    def test_partial_append_and_missing_target_still_restore_main_and_preserve_failure(self):
        for mode in ("partial","missing"):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as directory:
                options,events,main,modules,expected=self.fixture(directory,mode=mode);protected=set(main)
                with patch.dict(sys.modules,modules),patch.object(probe,"file_sha",return_value=expected):
                    with self.assertRaisesRegex(RuntimeError,"fixture incomplete"):probe.source_stack_probe(options)
                report=json.loads((options.out/"SOURCE_STACK.json").read_text())
                self.assertFalse(report["complete"]);self.assertTrue(report["cleanup"]["complete"])
                self.assertEqual(set(main),protected)
                self.assertTrue(any("partial append" in error or "no exact head" in error for error in report["errors"]))

    def test_protected_external_user_refuses_closure_deletion_and_keeps_unverified_result(self):
        with tempfile.TemporaryDirectory() as directory:
            options,events,main,modules,expected=self.fixture(directory,mode="external")
            with patch.dict(sys.modules,modules),patch.object(probe,"file_sha",return_value=expected):
                with self.assertRaisesRegex(RuntimeError,"fixture incomplete"):probe.source_stack_probe(options)
            report=json.loads((options.out/"SOURCE_STACK.json").read_text())
            self.assertFalse(report["complete"]);self.assertFalse(report["cleanup"]["complete"])
            self.assertIn("protected/external",report["cleanup"]["error"])
            self.assertNotIn("batch_remove",events);self.assertEqual(len(main),5)

    def test_frozen_scene_change_before_append_or_after_inspection_refuses(self):
        for after in (False,True):
            with self.subTest(after=after),tempfile.TemporaryDirectory() as directory:
                options,events,main,modules,expected=self.fixture(directory)
                values=[expected,"changed"] if after else ["changed"]
                with patch.dict(sys.modules,modules),patch.object(probe,"file_sha",side_effect=values):
                    with self.assertRaisesRegex(RuntimeError,"SHA differs|fixture incomplete"):
                        probe.source_stack_probe(options)
                if after:
                    report=json.loads((options.out/"SOURCE_STACK.json").read_text())
                    self.assertFalse(report["complete"]);self.assertTrue(report["cleanup"]["complete"])
                    self.assertEqual(len(main),1)
                else:self.assertNotIn("libraries_load",events)


if __name__ == "__main__":
    unittest.main()
