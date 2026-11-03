"""Delegated test author: buffer_peer; Root independently reviews all four files.

Controlled Blender boundaries only: Object.copy shares data/parent/material IDs;
Mesh.copy copies a mesh and its material-pointer array; Material.copy owns a new
embedded tree but retains external Image/Object references. user_map reports
incoming owners from the whole fake Main, attributing embedded trees and the
root collection to Material/Scene. RNA evaluation, COW storage, fit, pixels,
Blender's exact generated names, memory and native library loads are unverified.
"""
import copy
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import shield_library_cache as cache


class Matrix(tuple):
    @staticmethod
    def Identity(size):
        return Matrix(tuple(tuple(float(i == j) for j in range(size)) for i in range(size)))
    def copy(self):
        return Matrix(self)


class RNA:
    """Only declared ID pointer properties are exposed, as controlled RNA."""
    def __init__(self):
        self._custom, self._pointers = {}, set()
    @property
    def bl_rna(self):
        return NS(properties=[NS(type="POINTER", identifier=name) for name in sorted(self._pointers)])
    def pointer_property(self, name, value):
        setattr(self, name, value); self._pointers.add(name)
    def items(self):
        return self._custom.items()
    def get(self, name, default=None):
        return self._custom.get(name, default)
    def __setitem__(self, name, value):
        self._custom[name] = value


class ID(RNA):
    next_pointer = 100
    def __init__(self, env, name, kind):
        super().__init__()
        ID.next_pointer += 1
        self.env, self.name, self.kind, self.pointer = env, name, kind, ID.next_pointer
        self.deleted, self.animation_data = False, None
        self.use_fake_user, self.library, self.override_library = False, None, None
        self.pointer_property("id_data", self)
    def as_pointer(self):
        if self.deleted:
            raise ReferenceError("Fake RNA ID removed")
        return self.pointer


class Socket(RNA):
    def __init__(self, value=None, linked=False):
        super().__init__(); self.default_value, self.is_linked = value, linked


class Node(RNA):
    def __init__(self, kind, name, *, image=None, object=None):
        super().__init__(); self.type, self.name = kind, name
        self.inputs, self.outputs = [Socket(.5)], []
        if kind == "TEX_IMAGE": self.pointer_property("image", image)
        if kind == "TEX_COORD": self.pointer_property("object", object)
    def copy(self):
        result = Node(self.type, self.name)
        result._custom, result._pointers = self._custom.copy(), self._pointers.copy()
        for prop in self._pointers: setattr(result, prop, getattr(self, prop))
        result.inputs = [Socket(socket.default_value, socket.is_linked) for socket in self.inputs]
        result.outputs = ([Socket(socket.default_value, socket.is_linked) for socket in self.outputs]
                          if isinstance(self.outputs, list) else {key: Socket(v.default_value, v.is_linked) for key,v in self.outputs.items()})
        return result


class Tree(ID):
    def __init__(self, env, name, nodes):
        super().__init__(env, name, "trees"); self.nodes, self.interface = nodes, NS(items_tree=[])
        for node in nodes: node.pointer_property("id_data", self)
    def copy(self):
        result = Tree(self.env, self.name+".copy", [node.copy() for node in self.nodes])
        result._custom = self._custom.copy()
        result.interface.items_tree = list(self.interface.items_tree)
        return result


class Material(ID):
    def __init__(self, env, name, nodes):
        super().__init__(env, name, "materials")
        self.use_nodes, self.tint = True, (1., .5, .25)
        self.pointer_property("node_tree", Tree(env, name+"Tree", nodes))
        env.data.materials.add(self)
    def copy(self):
        if self.env.fail_copy == "material": raise RuntimeError("Injected material copy failure")
        result = Material(self.env, self.name+".copy", [])
        result.node_tree = self.node_tree.copy() if self.node_tree else None
        result._custom, result.tint = self._custom.copy(), self.tint
        if self.env.change_copy_names:
            result.name = "Straps_Unknown" if self.env.change_copy_names == "paint" else "Classifier was lost"
        return result


class Mesh(ID):
    def __init__(self, env, name, materials):
        super().__init__(env, name, "meshes")
        self.materials, self.shape_keys = list(materials), None
        self.vertices, self.uvs, self.normals, self.indices = [[0., 0., 0.], [1., .1, 0.]], [(0.,0.), (1.,1.)], [(0.,0.,1.)]*2, [0,1]
        env.data.meshes.add(self)
    def copy(self):
        if self.env.fail_copy == "mesh": raise RuntimeError("Injected mesh copy failure")
        result = Mesh(self.env, self.name+".copy", self.materials)
        for name in ("vertices", "uvs", "normals", "indices"): setattr(result, name, copy.deepcopy(getattr(self, name)))
        result._custom = self._custom.copy()
        return result


class Slot:
    def __init__(self, owner, index): self.owner, self.index = owner, index
    @property
    def link(self): return self.owner._slot_links.get(self.index, "DATA")
    @link.setter
    def link(self, value): self.owner._slot_links[self.index] = value
    @property
    def material(self):
        return self.owner._slot_overrides.get(self.index) if self.link == "OBJECT" else self.owner.data.materials[self.index]
    @material.setter
    def material(self, value):
        if self.link == "OBJECT": self.owner._slot_overrides[self.index] = value
        else: self.owner.data.materials[self.index] = value


class Object(ID):
    def __init__(self, env, name, data=None):
        super().__init__(env, name, "objects")
        self.type, self._data = ("MESH" if data is not None else "EMPTY"), data
        self._pointers.update(("data", "parent")); self.parent = None
        self.parent_type, self.instance_type, self.instance_collection = "OBJECT", "NONE", None
        self.rigid_body = self.rigid_body_constraint = self.soft_body = None
        self.modifiers, self.constraints, self.particle_systems = [], [], []
        self.light_linking = NS(receiver_collection=None, blocker_collection=None)
        self._slot_links, self._slot_overrides = {}, {}
        self.hide_render = self.hide_viewport = self.hidden = False
        self.matrix_basis = self.matrix_parent_inverse = Matrix.Identity(4)
        env.data.objects.add(self)
    @property
    def data(self): return self._data
    @data.setter
    def data(self, value):
        if value is not None or self.type == "EMPTY": self._data = value
    @property
    def material_slots(self): return [Slot(self, i) for i in range(len(self.data.materials) if self.data else 0)]
    def hide_set(self, value): self.hidden = value
    def copy(self):
        if self.env.fail_copy == "object": raise RuntimeError("Injected object copy failure")
        result = Object(self.env, self.name+".copy", self.data)
        result.parent, result.matrix_basis, result.matrix_parent_inverse = self.parent, self.matrix_basis.copy(), self.matrix_parent_inverse.copy()
        result._slot_links, result._slot_overrides = self._slot_links.copy(), self._slot_overrides.copy()
        result._custom, result._pointers = self._custom.copy(), self._pointers.copy()
        return result


class Registry(list):
    def __init__(self, env, kind): super().__init__(); self.env, self.kind = env, kind
    def add(self, item): self.append(item); return item
    def new(self, name, data=None):
        if self.kind != "objects": raise AssertionError("Unexpected fake new")
        return Object(self.env, name, data)


class Links(list):
    def link(self, ob):
        if ob in self: raise RuntimeError("Object already linked")
        self.append(ob)


def id_values(value):
    if isinstance(value, ID): return {value}
    if isinstance(value, dict): return set().union(*(id_values(v) for v in value.values()), set())
    if isinstance(value, (tuple, list)): return set().union(*(id_values(v) for v in value), set())
    return set()


class Environment:
    def __init__(self):
        self.fail_copy, self.change_copy_names, self.removed_batches, self.update_calls = None, False, [], 0
        self.data = NS(filepath="actor.blend")
        self.data.objects, self.data.meshes, self.data.materials = (Registry(self, key) for key in ("objects", "meshes", "materials"))
        self.scene, self.root_collection = ID(self, "Scene", "scenes"), ID(self, "Root", "collections")
        self.root_collection.objects = Links(); self.scene.collection = self.root_collection
        self.data.scenes, self.data.collections = [self.scene], [self.root_collection]
        self.data.user_map, self.data.batch_remove = self.user_map, self.batch_remove
        self.context = NS(scene=self.scene, view_layer=NS(update=self.update))
        self.types = NS(ID=ID, Object=Object)
        self.image = ID(self, "Artwork", "images")
        self.image.source, self.image.is_dirty, self.image.use_multiview = "FILE", False, False
        self.catalog = {"key":"almond_kite/pattern", "library":"shield.blend", "sha256":"fixed"}
        self.sha_calls, self.appends, self.selects, self.qualification_fault = [], [], [], None
        self.native = NS(read=lambda path:{"shields":[dict(self.catalog)]}, sha=self.sha)
        namespace = dict(n=self.native, H=Path("frozen"), R=Path("project"), Matrix=Matrix,
                         append_impl=self.append_original, select_impl=self.select_original, is_paint=self.is_paint)
        exec("def append(key, holder):\n    return append_impl(key, holder)\n"
             "def select(key, update, owner_palette=1, death=False, paint=True):\n"
             "    return select_impl(key, update, owner_palette, death, paint, append)\n", namespace)
        self.original_append, self.original_select = namespace["append"], namespace["select"]
    def update(self): self.update_calls += 1
    def sha(self, path): self.sha_calls.append(str(path)); return self.catalog["sha256"]
    @staticmethod
    def is_paint(material): return any(word in material.get("CAT_Source_Material_Name", material.name).lower() for word in ("paint", "pattern"))
    def holder(self):
        ob = self.data.objects.new("CaseHolder", None); self.root_collection.objects.link(ob); return ob
    def append_original(self, key, holder):
        self.appends.append((key, holder)); self.sha(Path("project")/self.catalog["library"])
        root = Object(self, "LibraryRoot"); root.parent = holder
        material = Material(self, "Shield_Straps_Paint", [Node("TEX_IMAGE","Artwork",image=self.image), Node("TEX_COORD","Frame",object=root)])
        board = Object(self, "Board", Mesh(self,"BoardMesh",[material, material])); board.parent = root
        back = Object(self, "Back", Mesh(self,"BackMesh",[material])); back.parent = root
        for ob in (root,board,back): self.root_collection.objects.link(ob)
        if self.qualification_fault: self.qualification_fault(root, board, material)
        return root, [board,back], dict(self.catalog)
    def select_original(self, key, update, owner_palette, death, paint, append):
        self.selects.append((key, update, owner_palette, death, paint, append))
        if death: return "native-death", owner_palette
        return append(key, self.holder())
    def user_map(self, *, subset):
        result = {item:set() for item in subset}
        def use(target, owner):
            if target in result: result[target].add(owner)
        for ob in self.data.objects:
            use(ob.data,ob); use(ob.parent,ob)
            # Native Object.mat references survive DATA mode and are enumerated
            # independently of matbits by object_foreach_id. Visibility is not
            # an ownership filter (the earlier fake incorrectly ignored these).
            for material in ob._slot_overrides.values():use(material,ob)
            for target in id_values(ob._custom): use(target,ob)
        for mesh in self.data.meshes:
            for material in mesh.materials: use(material,mesh)
        for material in self.data.materials:
            if material.node_tree:
                for node in material.node_tree.nodes:
                    for prop in node._pointers:
                        if prop != "id_data": use(getattr(node,prop),material)
        # Embedded root membership has Scene owner, not embedded Collection.
        for ob in self.root_collection.objects: use(ob,self.scene)
        for target in id_values(self.scene._custom): use(target,self.scene)
        for collection in self.data.collections:
            if collection is not self.root_collection:
                for ob in collection.objects: use(ob,collection)
        return result
    def batch_remove(self, *, ids):
        self.removed_batches.append(tuple(ids))
        for item in ids:
            if item.kind not in ("objects","meshes","materials"): raise AssertionError("Protected/nonowned ID removed")
            registry = getattr(self.data,item.kind)
            if item in registry: registry.remove(item)
            if item in self.root_collection.objects: self.root_collection.objects.remove(item)
            item.deleted = True
    def stamp(self, graph):
        return (tuple((ob.as_pointer(), ob.data.as_pointer() if ob.data else None,
            ob.parent.as_pointer() if ob.parent else None,tuple(ob.matrix_basis),
            tuple(tuple(v) for v in ob.data.vertices) if ob.data else (),
            tuple((s.link,s.material.as_pointer() if s.material else None) for s in ob.material_slots)) for ob in graph["objects"]),
            tuple((m.as_pointer(),m.tint,tuple((n.type,n.name,getattr(n,"object",None).as_pointer() if getattr(n,"object",None) else None,
                getattr(n,"image",None).as_pointer() if getattr(n,"image",None) else None) for n in m.node_tree.nodes)) for m in graph["materials"]))
    def cache(self, **kwargs): return cache.PristineShieldCache(self,self.original_select,self.original_append,stamp=self.stamp,**kwargs)


class CacheTests(unittest.TestCase):
    def test_hidden_data_object_and_none_slot_histories_are_remapped_without_source_changes(self):
        for history in ("DATA_KNOWN","OBJECT","DATA_NONE"):
            with self.subTest(history=history):
                env=Environment()
                def setup(root,board,material):
                    known=Material(env,"Shield_Known_Back",[]);known.tint=(.1,.2,.3)
                    board.data.materials[1]=known
                    slot=board.material_slots[0];slot.link="OBJECT"
                    slot.material=None if history=="DATA_NONE" else known
                    if history!="OBJECT":slot.link="DATA"
                env.qualification_fault=setup
                candidate=env.cache(enabled=True);key=env.catalog["key"]
                _,first,_=candidate.append(key,env.holder())
                def storage(graph):
                    return tuple((ob.as_pointer(),tuple((slot.link,
                        slot.material.as_pointer() if slot.material else None,
                        ob._slot_overrides[index].as_pointer() if ob._slot_overrides.get(index) else None)
                        for index,slot in enumerate(ob.material_slots))) for ob in graph["objects"])
                entry=candidate.entries[key];before=storage(entry["raw"]),storage(entry["master"])
                _,second,_=candidate.append(key,env.holder())
                for part in (first[0],second[0]):
                    slot=part.material_slots[0];hidden=part._slot_overrides[0]
                    self.assertEqual(slot.link,"OBJECT" if history=="OBJECT" else "DATA")
                    if history=="DATA_NONE":self.assertIsNone(hidden)
                    else:self.assertIs(hidden,part.data.materials[1])
                    visible=part.data.materials[1] if history=="OBJECT" else part.data.materials[0]
                    self.assertIs(slot.material,visible)
                self.assertEqual((storage(entry["raw"]),storage(entry["master"])),before)
                all_case_ids={ob.as_pointer() for ob in (*first,*second)}
                for graph in (entry["raw"],entry["master"]):
                    for material in graph["materials"]:
                        self.assertFalse(any(owner.as_pointer() in all_case_ids for owner in env.user_map(subset=(material,))[material]))
                candidate.close()
                self.assertTrue(candidate.report()["closed"])
                self.assertTrue(all(not part.deleted and not part.data.deleted for part in (*first,*second)))

    def test_unknown_inactive_object_material_refuses_cache_and_rolls_back(self):
        env=Environment();unknown=[]
        def setup(root,board,material):
            hidden=Material(env,"Unknown_Inactive",[]);unknown.append(hidden)
            slot=board.material_slots[0];slot.link="OBJECT";slot.material=hidden;slot.link="DATA"
        env.qualification_fault=setup;candidate=env.cache(enabled=True);key=env.catalog["key"]
        root,parts,_=candidate.append(key,env.holder())
        self.assertIn("Hidden object material",candidate.report()["fallback_reasons"][key])
        self.assertEqual(candidate.report()["keys"],0)
        self.assertEqual(candidate.report()["owned_master_ids"],0)
        self.assertIs(parts[0]._slot_overrides[0],unknown[0])
        self.assertEqual(parts[0].material_slots[0].link,"DATA")
        candidate.close()
        self.assertFalse(root.deleted or unknown[0].deleted or any(part.deleted for part in parts))

    def test_exact_readonly_struct_rna_type_is_schema_even_when_fake_is_id(self):
        env=Environment()
        class SchemaOwner(RNA):
            @property
            def bl_rna(self):return self.schema
        # Deliberately inherits the fake ID class: this reproduces the old
        # isinstance(item, bpy.types.ID) rejection instead of bypassing it.
        class StructRNA(ID):pass
        owner=SchemaOwner();schema=StructRNA(env,"Object schema","schemas")
        prop=NS(type="POINTER",identifier="rna_type",is_readonly=True,fixed_type=NS(identifier="Struct"))
        schema.properties=[prop];owner.schema=schema;owner.rna_type=schema
        self.assertIsInstance(owner.rna_type,env.types.ID)
        cache._pointers(owner,env,lambda *args:False)

    def test_rna_type_lookalikes_and_unknown_real_id_pointers_remain_rejected(self):
        env=Environment()
        class SchemaOwner(RNA):
            @property
            def bl_rna(self):return self.schema
        for fault in ("writable","wrong_fixed_type","wrong_schema_pointer","real_main_id","other_property"):
            with self.subTest(fault=fault):
                owner=SchemaOwner();schema=ID(env,"Expected schema","schemas")
                prop=NS(type="POINTER",identifier="rna_type",is_readonly=True,fixed_type=NS(identifier="Struct"))
                schema.properties=[prop];owner.schema=schema;owner.rna_type=schema
                if fault=="writable":prop.is_readonly=False
                elif fault=="wrong_fixed_type":prop.fixed_type=NS(identifier="Object")
                elif fault=="wrong_schema_pointer":owner.rna_type=ID(env,"Different schema","schemas")
                elif fault=="real_main_id":owner.rna_type=Object(env,"rna_type")
                else:
                    prop.identifier="unknown_target";owner.unknown_target=Object(env,"ordinary dependency")
                with self.assertRaisesRegex(cache.UnsupportedLibrary,"Unknown ID dependency"):
                    cache._pointers(owner,env,lambda *args:False)

    def test_private_dependency_injection_retains_original_code_and_globals(self):
        env=Environment(); candidate=env.cache(enabled=True)
        self.assertIs(candidate._selector.__code__, env.original_select.__code__)
        self.assertIs(env.original_select.__globals__["append"],env.original_append)
        candidate.select(env.catalog["key"],object(),owner_palette=4,paint=False)
        self.assertEqual(env.selects[-1][2:5],(4,False,False))
        self.assertEqual(len(env.appends),1)
        self.assertIs(env.original_select.__globals__["append"],env.original_append)

    def test_default_disabled_and_enabled_death_delegate_without_cache(self):
        env=Environment(); candidate=env.cache(); token=object()
        candidate.select(env.catalog["key"],token,owner_palette=6,paint=False)
        self.assertIs(env.selects[-1][-1],env.original_append)
        self.assertEqual(candidate.entries,{})
        candidate=env.cache(enabled=True)
        self.assertEqual(candidate.select(env.catalog["key"],token,death=True), ("native-death",1))
        self.assertEqual(candidate.report()["logical_appends"],0)

    def test_capture_class_injects_instance_selector_without_changing_baseline_method(self):
        env=Environment(); namespace=dict(shield_select=env.original_select)
        exec("class Baseline:\n"
             "    def __init__(self, key):\n        self.rows=[]\n        self.add(key)\n        self.add(key)\n"
             "    def add(self, key):\n        self.rows.append(shield_select(key, None))\n"
             "    def verify(self):\n        return {'original_guard': True}\n",namespace)
        base=namespace["Baseline"]; original=cache.PristineShieldCache
        def with_stamp(*args,**kwargs):return original(*args,stamp=env.stamp,**kwargs)
        with patch.object(cache,"PristineShieldCache",with_stamp):
            cls=cache.capture_class(base,env,enabled=True); candidate=cls(env.catalog["key"])
        self.assertEqual((len(candidate.rows),len(env.appends)),(2,1))
        self.assertEqual(candidate.verify(),{"original_guard":True})
        self.assertIs(base.add.__globals__["shield_select"],env.original_select)
        candidate.shield_cache.close()
        self.assertEqual(candidate.verify(),{"original_guard":True})

    def test_each_logical_append_is_fresh_graph_with_shared_images_and_internal_frames(self):
        env=Environment(); candidate=env.cache(enabled=True); holder=env.holder(); key=env.catalog["key"]
        first,parts,_=candidate.append(key,holder); second,other,_=candidate.append(key,holder)
        self.assertEqual((len(env.appends),candidate.report()["cache_hits"]),(1,1))
        self.assertIsNot(first,second); self.assertIsNot(parts[0].data,other[0].data)
        a,b=parts[0].material_slots[0].material,other[0].material_slots[0].material
        self.assertIsNot(a,b); self.assertIs(a,parts[1].material_slots[0].material)
        self.assertIs(parts[0].material_slots[1].material,a)
        self.assertIs(a.node_tree.nodes[0].image,env.image)
        self.assertIs(a.node_tree.nodes[1].object,first)
        self.assertIs(b.node_tree.nodes[1].object,second)
        self.assertIs(parts[0].parent,first); self.assertIs(first.parent,holder)
        self.assertEqual((parts[0].data.uvs,parts[0].data.normals,parts[0].data.indices),
                         (other[0].data.uvs,other[0].data.normals,other[0].data.indices))
        self.assertEqual(candidate.origins[parts[0].as_pointer()],(key,0))
        self.assertNotIn(first.as_pointer(),candidate._owned)
        self.assertGreaterEqual(len(env.sha_calls),2)

    def test_instance_mutation_cannot_poison_pristine_or_next_template(self):
        env=Environment(); candidate=env.cache(enabled=True); key=env.catalog["key"]
        _,first,_=candidate.append(key,env.holder())
        first[0].data.vertices[0][1]=123.
        first[0].material_slots[0].material.tint=(0.,0.,0.)
        _,second,_=candidate.append(key,env.holder())
        self.assertEqual(second[0].data.vertices[0],[0.,0.,0.])
        self.assertEqual(second[0].material_slots[0].material.tint,(1.,.5,.25))
        self.assertTrue(candidate.verify()["enabled"])

    def test_master_tampering_refuses_before_additional_case_clones(self):
        env=Environment(); candidate=env.cache(enabled=True); key=env.catalog["key"]
        candidate.append(key,env.holder()); candidate.entries[key]["master"]["parts"][0].data.vertices[0][0]=7.
        count=len(env.data.objects)
        with self.assertRaisesRegex(RuntimeError,"master changed"): candidate.append(key,env.holder())
        self.assertEqual(len(env.data.objects),count+1)

    def test_main_change_is_refused_before_stale_ids_are_dereferenced(self):
        env=Environment(); candidate=env.cache(enabled=True); key=env.catalog["key"]
        candidate.append(key,env.holder())
        for item in candidate._owned.values(): item.deleted=True
        env.data.filepath="other.blend"
        with self.assertRaisesRegex(RuntimeError,"different Blender Main"): candidate.append(key,env.holder())

    def test_graph_qualification_rejects_known_nonstatic_and_external_dependencies(self):
        faults=[lambda r,o,m:setattr(o,"animation_data",object()),lambda r,o,m:o.modifiers.append(object()),
            lambda r,o,m:setattr(o.data,"shape_keys",object()),lambda r,o,m:setattr(o,"parent_type","BONE"),
            lambda r,o,m:m.node_tree.nodes.append(Node("GROUP","Nested")),
            lambda r,o,m:m.node_tree.nodes[0].inputs.append(Socket(r)),
            lambda r,o,m:m.__setitem__("nested",{"target":r}),
            lambda r,o,m:m.node_tree.nodes[0].pointer_property("unknown_target",r),
            lambda r,o,m:m.node_tree.interface.items_tree.append(Socket(r)),
            lambda r,o,m:m.node_tree.nodes[0].inputs[0].__setitem__("target",r),
            lambda r,o,m:setattr(m.node_tree,"animation_data",object()),
            lambda r,o,m:setattr(o.light_linking,"receiver_collection",o.env.root_collection),
            lambda r,o,m:setattr(m.node_tree.nodes[1],"object",o.env.holder())]
        for fault in faults:
            with self.subTest(fault=fault):
                env=Environment(); holder=env.holder();root,parts,_=env.append_original(env.catalog["key"],holder)
                fault(root,parts[0],parts[0].material_slots[0].material)
                with self.assertRaises(cache.UnsupportedLibrary):cache.qualify_graph((root,*parts),root,holder,env)

    def test_unsupported_key_falls_back_once_and_retains_valid_first_native_append(self):
        env=Environment();env.qualification_fault=lambda r,o,m:o.modifiers.append(object())
        candidate=env.cache(enabled=True);holder=env.holder();key=env.catalog["key"]
        root,parts,_=candidate.append(key,holder)
        self.assertIs(root.parent,holder);self.assertEqual(len(env.appends),1)
        self.assertIn(key,candidate.report()["fallback_reasons"])
        candidate.append(key,holder);self.assertEqual(len(env.appends),2)
        self.assertFalse(root.deleted);self.assertFalse(any(part.deleted for part in parts))
        candidate.close();self.assertFalse(root.deleted)

    def test_classifier_failure_removes_unused_master_holder_before_fallback(self):
        for classifier in ("all","paint"):
            with self.subTest(classifier=classifier):
                env=Environment();env.change_copy_names=classifier;candidate=env.cache(enabled=True)
                root,parts,_=candidate.append(env.catalog["key"],env.holder())
                self.assertEqual(candidate.report()["owned_master_ids"],0)
                self.assertEqual(len(env.data.objects),4)
                candidate.close();self.assertFalse(root.deleted)

    def test_changed_library_catalog_refuses_before_native_load_or_new_clones(self):
        env=Environment();candidate=env.cache(enabled=True);key=env.catalog["key"];holder=env.holder()
        candidate.append(key,holder); count=len(env.data.objects)
        env.catalog["sha256"]="changed"
        with self.assertRaisesRegex(RuntimeError,"input changed"):candidate.append(key,holder)
        self.assertEqual((len(env.appends),len(env.data.objects)),(1,count))

    def test_nested_custom_property_bound_and_identity_random_shader_refuse(self):
        env=Environment();holder=env.holder();root,parts,_=env.append_original(env.catalog["key"],holder)
        material=parts[0].material_slots[0].material
        value=0
        for _ in range(11):value={"nested":value}
        material["deep"]=value
        with self.assertRaisesRegex(cache.UnsupportedLibrary,"depth"):
            cache.qualify_graph((root,*parts),root,holder,env)
        material._custom.clear(); node=Node("OBJECT_INFO","IdentityRandom")
        node.outputs={"Random":Socket(.5,linked=True)}
        material.node_tree.nodes.append(node)
        with self.assertRaisesRegex(cache.UnsupportedLibrary,"random"):
            cache.qualify_graph((root,*parts),root,holder,env)

    def test_partial_clone_copy_failure_removes_only_new_copy_ids(self):
        env=Environment();candidate=env.cache(enabled=True);key=env.catalog["key"]
        candidate.append(key,env.holder());holder=env.holder()
        before={kind:set(getattr(env.data,kind)) for kind in ("objects","meshes","materials")}
        env.fail_copy="material"
        with self.assertRaisesRegex(RuntimeError,"copy failure"):candidate.append(key,holder)
        for kind,ids in before.items():self.assertEqual(set(getattr(env.data,kind)),ids)
        candidate.verify()

    def test_close_removes_only_master_ids_preserves_cases_images_and_is_idempotent(self):
        env=Environment();candidate=env.cache(enabled=True);root,parts,_=candidate.append(env.catalog["key"],env.holder())
        case_ids={root,*parts,*(part.data for part in parts),*(slot.material for part in parts for slot in part.material_slots)}
        owned=set(candidate._owned.values());result=candidate.close()
        self.assertTrue(result["closed"]);self.assertTrue(all(item.deleted for item in owned))
        self.assertTrue(all(not item.deleted for item in case_ids));self.assertFalse(env.image.deleted)
        count=len(env.removed_batches);candidate.close();self.assertEqual(len(env.removed_batches),count)

    def test_foreign_user_guard_preflights_entire_close_before_any_delete(self):
        for use in ("mesh","parent","scene_property"):
            with self.subTest(use=use):
                env=Environment();candidate=env.cache(enabled=True);key=env.catalog["key"]
                candidate.append(key,env.holder());graph=candidate.entries[key]["master"]
                if use=="mesh":Object(env,"Foreign",graph["parts"][0].data)
                elif use=="parent":Object(env,"Foreign").parent=graph["root"]
                else:env.scene["foreign_reference"]=graph["root"]
                before=len(env.removed_batches)
                with self.assertRaisesRegex(RuntimeError,"foreign|scene custom"):candidate.close()
                self.assertEqual(len(env.removed_batches),before)
                self.assertTrue(all(not item.deleted for item in candidate._owned.values()))

    def test_cleanup_refusal_reports_actual_external_target_and_owner_without_deleting(self):
        env=Environment();candidate=env.cache(enabled=True);key=env.catalog["key"]
        _,parts,_=candidate.append(key,env.holder())
        target=candidate.entries[key]["master"]["parts"][0].data
        foreign=Object(env,"Actual foreign mesh owner",target)
        foreign.library=NS(filepath="C:/library/source.blend")
        before=len(env.removed_batches)
        with self.assertRaisesRegex(RuntimeError,"foreign ID users") as raised:candidate.close()
        diagnostic=candidate.report().get("last_cleanup_refusal")
        self.assertIsInstance(diagnostic,dict)
        self.assertEqual(diagnostic["candidate_count"],len(candidate._owned))
        self.assertEqual(diagnostic["blocked_target_count"],1)
        edge=diagnostic["edges"][0];owner=edge["incoming"][0]
        self.assertEqual((edge["target"]["pointer"],edge["target"]["name"],edge["target"]["rna_type"]),
                         (target.as_pointer(),target.name,"Mesh"))
        self.assertEqual(edge["target"]["id_scope"],"delete_candidate")
        self.assertEqual((owner["pointer"],owner["name"],owner["rna_type"],owner["id_scope"]),
                         (foreign.as_pointer(),foreign.name,"Object","external_main"))
        self.assertEqual(owner["library_path"],foreign.library.filepath)
        self.assertFalse(owner["is_embedded_data"] or owner["is_evaluated"])
        self.assertIsNone(owner["known_instance_origin"])
        payload=str(raised.exception).split(": ",1)[1]
        self.assertEqual(json.loads(payload),json.loads(json.dumps(diagnostic,allow_nan=False)))
        self.assertEqual(len(env.removed_batches),before)
        self.assertFalse(foreign.deleted or any(part.deleted for part in parts))
        self.assertTrue(all(not item.deleted for item in candidate._owned.values()))

    def test_cleanup_refusal_identifies_known_case_source_origin(self):
        env=Environment();candidate=env.cache(enabled=True);key=env.catalog["key"]
        _,parts,_=candidate.append(key,env.holder())
        target=candidate.entries[key]["master"]["root"]
        parts[0].parent=target  # Inject the forbidden case-to-master dependency.
        with self.assertRaisesRegex(RuntimeError,"foreign ID users"):candidate.close()
        diagnostic=candidate.report().get("last_cleanup_refusal")
        self.assertIsInstance(diagnostic,dict)
        owner=next(owner for edge in diagnostic["edges"] for owner in edge["incoming"]
                   if owner["pointer"]==parts[0].as_pointer())
        self.assertEqual(owner["id_scope"],"known_case_source")
        self.assertEqual(tuple(owner["known_instance_origin"]),(key,0))
        self.assertIs(parts[0].parent,target)
        self.assertFalse(parts[0].deleted or target.deleted)

    def test_cleanup_refusal_bounds_targets_owners_and_metadata_with_true_counts(self):
        env=Environment();candidate=env.cache(enabled=True)
        candidate.append(env.catalog["key"],env.holder())
        targets=sorted((item for item in candidate._owned.values() if isinstance(item,Object)),key=lambda item:item.as_pointer())
        self.assertGreater(len(targets),4)
        for target in targets:
            for index in range(7):
                owner=Object(env,"External owner "+str(index)+"x"*500)
                owner.parent=target;owner.library=NS(filepath="C:/"+"long-library-path/"*40)
        before=len(env.removed_batches)
        with self.assertRaisesRegex(RuntimeError,"foreign ID users") as raised:candidate.close()
        diagnostic=candidate.report().get("last_cleanup_refusal")
        self.assertIsInstance(diagnostic,dict)
        self.assertEqual((diagnostic["max_targets"],diagnostic["max_incoming_per_target"]),(4,4))
        self.assertEqual(diagnostic["blocked_target_count"],len(targets))
        self.assertEqual(len(diagnostic["edges"]),4)
        for edge in diagnostic["edges"]:
            self.assertEqual(edge["foreign_owner_count"],7)
            self.assertEqual(len(edge["incoming"]),4)
            for descriptor in [edge["target"],*edge["incoming"]]:
                self.assertLessEqual(len(descriptor["name"]),96)
                self.assertLessEqual(len(descriptor["rna_type"]),96)
                self.assertLessEqual(len(descriptor["library_path"] or ""),160)
        payload=str(raised.exception).split(": ",1)[1]
        self.assertLess(len(payload.encode()),16*1024)
        self.assertEqual(json.loads(payload),json.loads(json.dumps(diagnostic,allow_nan=False)))
        self.assertEqual(len(env.removed_batches),before)
        self.assertTrue(all(not item.deleted for item in candidate._owned.values()))


if __name__=="__main__":unittest.main()
