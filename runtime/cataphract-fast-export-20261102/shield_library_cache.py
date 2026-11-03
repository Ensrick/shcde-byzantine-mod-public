"""Opt-in pristine shield append cache; frozen selection recipes stay intact.

Every logical append receives new Object/Mesh/Material IDs. Only original Image
IDs are shared. Unknown dependencies use the original append path for that key.
No bpy import or native operation occurs when this module is imported.
"""
from pathlib import Path
import json
import types


class UnsupportedLibrary(RuntimeError):
    pass


def private_function(function, **dependencies):
    result = types.FunctionType(function.__code__, dict(function.__globals__, **dependencies),
        function.__name__, function.__defaults__, function.__closure__)
    result.__kwdefaults__ = function.__kwdefaults__
    return result


def _properties(owner, bpy, depth=0, budget=None):
    """Reject custom ID dependencies, without serializing arbitrary RNA."""
    budget = [4096] if budget is None else budget
    if depth > 8:
        raise UnsupportedLibrary("Nested custom-property depth")
    def value(item, level=depth):
        if level > 8:
            raise UnsupportedLibrary("Nested custom-property depth")
        budget[0] -= 1
        if budget[0] < 0:
            raise UnsupportedLibrary("Custom-property capacity")
        if isinstance(item, bpy.types.ID):
            raise UnsupportedLibrary("Custom-property ID dependency")
        if item is None or isinstance(item, (str, int, float, bool, bytes)):
            return item
        if hasattr(item, "items"):
            return tuple((key, value(v, level+1)) for key, v in item.items())
        if isinstance(item, (list, tuple)) or type(item).__name__ == "IDPropertyArray":
            return tuple(value(v, level+1) for v in item)
        raise UnsupportedLibrary("Unknown custom-property storage")
    return tuple((key, value(item)) for key, item in owner.items())


def _pointers(owner, bpy, allowed):
    for prop in owner.bl_rna.properties:
        if prop.type == "POINTER":
            item = getattr(owner, prop.identifier)
            # RNA's schema is metadata, not a Blender Main ownership edge.
            # Require the actual owner schema identity; a similarly named ID
            # property or another Struct must still pass the normal ID gate.
            if (prop.identifier == "rna_type" and prop.is_readonly is True
                    and getattr(prop.fixed_type, "identifier", None) == "Struct"
                    and item.as_pointer() == owner.bl_rna.as_pointer()):
                continue
            if isinstance(item, bpy.types.ID) and item != owner and not allowed(prop.identifier, item):
                raise UnsupportedLibrary("Unknown ID dependency: "+prop.identifier)
    _properties(owner, bpy)


def qualify_graph(objects, root, holder, bpy):
    """Narrow static MESH/EMPTY graph, embedded shader tree and explicit IDs."""
    objects = tuple(objects)
    if not objects or len(objects) > 64 or root not in objects:
        raise UnsupportedLibrary("Unexpected shield object graph")
    object_set, materials = set(objects), set()
    for ob in objects:
        if (ob.type not in ("MESH", "EMPTY") or ob.animation_data or len(ob.modifiers)
                or len(ob.constraints) or len(ob.particle_systems) or ob.parent_type != "OBJECT"
                or ob.instance_type != "NONE" or ob.instance_collection
                or ob.rigid_body or ob.rigid_body_constraint or ob.soft_body):
            raise UnsupportedLibrary("Nonstatic shield object dependencies")
        if getattr(getattr(ob, "field", None), "type", "NONE") != "NONE":
            raise UnsupportedLibrary("Shield force field")
        if ob.parent not in object_set and ob.parent is not None and not (ob == root and ob.parent == holder):
            raise UnsupportedLibrary("External shield parent")
        if ob.type == "EMPTY" and ob.data is not None:
            raise UnsupportedLibrary("EMPTY has external data")
        for field in ("receiver_collection", "blocker_collection"):
            if getattr(ob.light_linking, field):
                raise UnsupportedLibrary("Shield light-link dependency")
        for slot in ob.material_slots:
            if slot.material:
                materials.add(slot.material)
        if ob.type == "MESH":
            mesh = ob.data
            if mesh.animation_data or mesh.shape_keys:
                raise UnsupportedLibrary("Animated shield mesh")
            materials.update(material for material in mesh.materials if material)
            _pointers(mesh, bpy, lambda prop, item: False)
        _pointers(ob, bpy, lambda prop, item: (prop == "data" and item == ob.data)
            or (prop == "parent" and item == ob.parent) or (prop == "active_material" and item in materials))
    if len(materials) > 64:
        raise UnsupportedLibrary("Shield material capacity")
    for material in materials:
        tree = material.node_tree
        if material.animation_data or (tree and tree.animation_data):
            raise UnsupportedLibrary("Animated shield material")
        _pointers(material, bpy, lambda prop, item: prop == "node_tree" and item == tree)
        if tree is None:
            continue
        if len(tree.nodes) > 256:
            raise UnsupportedLibrary("Shield node capacity")
        _pointers(tree, bpy, lambda prop, item: False)
        for interface in tree.interface.items_tree:
            _properties(interface, bpy)
            if isinstance(getattr(interface, "default_value", None), bpy.types.ID):
                raise UnsupportedLibrary("Interface ID default")
        for node in tree.nodes:
            if node.type in ("GROUP", "SCRIPT"):
                raise UnsupportedLibrary("Nested or scripted shield shader")
            if node.type == "OBJECT_INFO" and node.outputs["Random"].is_linked:
                raise UnsupportedLibrary("Object identity random shader")
            _pointers(node, bpy, lambda prop, item: (prop == "image" and node.type == "TEX_IMAGE")
                or (prop == "object" and node.type == "TEX_COORD" and item in object_set)
                or (prop == "id_data" and item == tree))
            if node.type == "TEX_IMAGE" and node.image and (node.image.source != "FILE"
                    or node.image.is_dirty or node.image.use_multiview):
                raise UnsupportedLibrary("Nonstatic shield image")
            for socket in (*node.inputs, *node.outputs):
                _properties(socket, bpy)
                if isinstance(getattr(socket, "default_value", None), bpy.types.ID):
                    raise UnsupportedLibrary("Shader socket ID default")
    return tuple(materials)


class PristineShieldCache:
    def __init__(self, bpy, original_select, original_append, *, enabled=False, observe=False, stamp=None):
        if type(enabled) is not bool or type(observe) is not bool:
            raise ValueError("Explicit pristine-cache modes required")
        self.bpy, self.original_select, self.original_append = bpy, original_select, original_append
        self.enabled, self.observe, self.stamp = enabled, observe, stamp
        self.n, self.H, self.R = (original_append.__globals__[key] for key in ("n", "H", "R"))
        self.Matrix = original_append.__globals__["Matrix"]
        self._selector = private_function(original_select, append=self.append)
        self.entries, self.fallbacks, self.origins, self._owned = {}, {}, {}, {}
        self.calls, self.loads, self.hits, self._identity, self._closed = 0, 0, 0, None, False
        self.last_cleanup_refusal = None

    def _main(self):
        identity = (self.bpy.data.filepath, tuple((scene.name, scene.as_pointer(), getattr(scene,"session_uid",None))
                                               for scene in self.bpy.data.scenes))
        if self._identity is None:
            self._identity = identity
        if self._identity != identity:
            raise RuntimeError("Pristine shield cache belongs to a different Blender Main")
        if self._closed:
            raise RuntimeError("Pristine shield cache is closed")

    def select(self, key, update, owner_palette=1, death=False, paint=True):
        if death or not (self.enabled or self.observe):
            return self.original_select(key, update, owner_palette=owner_palette, death=death, paint=paint)
        return self._selector(key, update, owner_palette=owner_palette, death=death, paint=paint)

    def _holder(self):
        ob = self.bpy.data.objects.new("CAT_Pristine_Shield_Holder", None)
        self._owned[ob.as_pointer()] = ob
        self.bpy.context.scene.collection.objects.link(ob)
        return ob

    def _hide(self, objects):
        for ob in objects:
            ob.hide_render = True
            ob.hide_set(True)

    def _seal(self, graph):
        if self.stamp:
            return self.stamp(graph)
        return (tuple((ob.as_pointer(), ob.data.as_pointer() if ob.data else None,
                       ob.parent.as_pointer() if ob.parent else None,
                       tuple(tuple(row) for row in ob.matrix_basis), tuple((s.link, s.material.as_pointer() if s.material else None)
                       for s in ob.material_slots), self.n.c.mesh_hash(ob) if ob.type == "MESH" else None)
                      for ob in graph["objects"]),
                tuple((material.as_pointer(), self.n.graph(material), _properties(material, self.bpy),
                       tuple((node.name, node.object.as_pointer() if node.object else None)
                             for node in (material.node_tree.nodes if material.node_tree else []) if node.type == "TEX_COORD"))
                      for material in graph["materials"]))

    def _clone(self, source, holder):
        objects, meshes, materials = {}, {}, {}
        created = []
        def own(item):
            created.append(item)
            return item
        try:
            for ob in source["objects"]:
                objects[ob] = own(ob.copy())
            for ob in source["objects"]:
                if ob.type == "MESH" and ob.data not in meshes:
                    meshes[ob.data] = own(ob.data.copy())
            for material in source["materials"]:
                copied = materials[material] = own(material.copy())
                if ("Straps" in copied.name) != ("Straps" in material.name):
                    raise UnsupportedLibrary("Copied material changes native Straps classifier")
                is_paint = self.original_select.__globals__["is_paint"]
                if is_paint(copied) != is_paint(material):
                    raise UnsupportedLibrary("Copied material changes native paint classifier")
                if copied.node_tree:
                    for node in copied.node_tree.nodes:
                        if node.type == "TEX_COORD" and node.object:
                            node.object = objects[node.object]
            for old, copied in meshes.items():
                for index, material in enumerate(old.materials):
                    copied.materials[index] = materials[material] if material else None
            for old, copied in objects.items():
                if old.type == "MESH":
                    copied.data = meshes[old.data]
                copied.parent = objects.get(old.parent)
                for index, slot in enumerate(old.material_slots):
                    copied_slot = copied.material_slots[index]
                    # Object.copy retains even inactive Object.mat references.
                    # Expose/remap that storage only on our fresh owned copy;
                    # DATA assignments alone leave the old hidden ID alive.
                    copied_slot.link = "OBJECT"
                    hidden = copied_slot.material
                    if hidden is not None and hidden not in materials:
                        raise UnsupportedLibrary("Hidden object material outside qualified graph")
                    copied_slot.material = materials[hidden] if hidden else None
                    copied_slot.link = slot.link
                    copied_slot.material = materials[slot.material] if slot.material else None
                self.bpy.context.scene.collection.objects.link(copied)
                copied.hide_render = False; copied.hide_viewport = False; copied.hide_set(False)
            root = objects[source["root"]]
            root.parent = holder
            root.matrix_parent_inverse = self.Matrix.Identity(4)
            root.matrix_basis = self.Matrix.Identity(4)
            self.bpy.context.view_layer.update()
            graph = dict(objects=tuple(objects.values()), root=root,
                parts=tuple(objects[part] for part in source["parts"]), materials=tuple(materials.values()))
            return graph, created
        except BaseException:
            self._remove(created)
            raise

    def _remove(self, ids):
        ids = set(ids)
        if not ids:
            return
        scene = self.bpy.context.scene
        def custom_refs(value, level=0):
            if level > 8:
                raise RuntimeError("Scene custom-property depth prevents safe pristine cleanup")
            if isinstance(value, self.bpy.types.ID):
                return {value}
            if hasattr(value, "items"):
                return set().union(*(custom_refs(item, level+1) for _, item in value.items()))
            if isinstance(value, (list, tuple)):
                return set().union(*(custom_refs(item, level+1) for item in value))
            return set()
        if (custom_refs(dict(scene.items())) | custom_refs(dict(scene.collection.items()))) & ids:
            raise RuntimeError("Refuse pristine cleanup with scene custom-property users")
        users = self.bpy.data.user_map(subset=ids)
        blocked = []
        for item, incoming in users.items():
            allowed = ids | ({scene, scene.collection} if isinstance(item, self.bpy.types.Object) else set())
            if incoming-allowed:
                blocked.append((item, incoming-allowed))
        if blocked:
            def describe(item):
                pointer = item.as_pointer()
                scope = ("delete_candidate" if item in ids else "owned_master" if pointer in self._owned
                    else "known_case_source" if pointer in self.origins else "external_main")
                library = getattr(item, "library", None)
                return dict(pointer=pointer, rna_type=getattr(item.bl_rna,"identifier",type(item).__name__)[:96],
                    name=item.name[:96], id_scope=scope,
                    library_path=library.filepath[:160] if library else None,
                    is_embedded_data=bool(getattr(item,"is_embedded_data",False)),
                    is_evaluated=bool(getattr(item,"is_evaluated",False)),
                    known_instance_origin=self.origins.get(pointer))
            self.last_cleanup_refusal = dict(candidate_count=len(ids), blocked_target_count=len(blocked),
                max_targets=4, max_incoming_per_target=4, edges=[dict(target=describe(item),
                    foreign_owner_count=len(incoming), incoming=[describe(owner) for owner in
                        sorted(incoming,key=lambda owner:owner.as_pointer())[:4]])
                    for item,incoming in sorted(blocked,key=lambda row:row[0].as_pointer())[:4]])
            raise RuntimeError("Refuse pristine cleanup with foreign ID users: "+
                json.dumps(self.last_cleanup_refusal,sort_keys=True,allow_nan=False))
        self.bpy.data.batch_remove(ids=tuple(ids))

    def append(self, key, holder):
        self._main()
        self.calls += 1
        if not self.enabled or key in self.fallbacks:
            self.loads += 1
            root, parts, entry = self.original_append(key, holder)
            for index, ob in enumerate(parts): self.origins[ob.as_pointer()] = (key, index)
            return root, parts, entry
        if key in self.entries:
            entry = next(row for row in self.n.read(self.H/"inputs.json")["shields"] if row["key"] == key)
            if entry != self.entries[key]["entry"] or self.n.sha(self.R/entry["library"]) != entry["sha256"]:
                raise RuntimeError("Pristine shield library input changed")
            self._verify_entry(self.entries[key])
            self.hits += 1
        else:
            if len(self.entries)+len(self.fallbacks) >= 23:
                raise RuntimeError("Pristine shield key capacity exceeded")
            before = {kind: {item.as_pointer() for item in getattr(self.bpy.data, kind)}
                      for kind in ("objects", "meshes", "materials")}
            raw_holder = self._holder()
            self.loads += 1
            root, parts, entry = self.original_append(key, raw_holder)
            objects = tuple(ob for ob in self.bpy.data.objects
                if ob.as_pointer() not in before["objects"] and ob != raw_holder)
            master_holder = None
            try:
                materials = qualify_graph(objects, root, raw_holder, self.bpy)
                raw = dict(objects=objects, root=root, parts=tuple(parts), materials=materials)
                master_holder = self._holder()
                master, created = self._clone(raw, master_holder)
            except UnsupportedLibrary as error:
                self.fallbacks[key] = str(error)
                root.parent = holder
                root.matrix_parent_inverse = self.Matrix.Identity(4); root.matrix_basis = self.Matrix.Identity(4)
                holders = [raw_holder] + ([master_holder] if master_holder is not None else [])
                pointers = [ob.as_pointer() for ob in holders]
                self._remove(holders)
                for pointer in pointers: self._owned.pop(pointer, None)
                self.bpy.context.view_layer.update()
                for index, ob in enumerate(parts): self.origins[ob.as_pointer()] = (key, index)
                return root, parts, entry
            for kind in ("objects", "meshes", "materials"):
                for item in getattr(self.bpy.data, kind):
                    if item.as_pointer() not in before[kind]: self._owned[item.as_pointer()] = item
            self._hide((*raw["objects"], raw_holder, *master["objects"], master_holder))
            self.entries[key] = dict(entry=entry, raw=raw, master=master,
                seals=(self._seal(raw), self._seal(master)))
        instance, _ = self._clone(self.entries[key]["master"], holder)
        for index, ob in enumerate(instance["parts"]): self.origins[ob.as_pointer()] = (key, index)
        return instance["root"], list(instance["parts"]), self.entries[key]["entry"]

    def verify(self):
        self._main()
        for value in self.entries.values():
            self._verify_entry(value)
        return self.report()

    def _verify_entry(self, value):
        if (self._seal(value["raw"]), self._seal(value["master"])) != value["seals"]:
            raise RuntimeError("Pristine shield master changed")

    def report(self):
        return dict(enabled=self.enabled, observe=self.observe, logical_appends=self.calls,
            native_library_loads=self.loads, cache_hits=self.hits, keys=len(self.entries),
            fallback_reasons=dict(self.fallbacks), owned_master_ids=len(self._owned), closed=self._closed,
            last_cleanup_refusal=self.last_cleanup_refusal)

    def close(self):
        if self._closed:
            return self.report()
        self.verify()
        self._remove(self._owned.values())
        self._owned.clear(); self.entries.clear(); self._closed = True
        return self.report()


def capture_class(base, bpy, *, enabled=False, observe=False):
    """Instance-only selector injection; original add/selector bytecode retained."""
    add = base.add
    selector = add.__globals__["shield_select"]
    class CachedCapture(base):
        def __init__(self, *args, **kwargs):
            self.shield_cache = PristineShieldCache(bpy, selector, selector.__globals__["append"],
                                                   enabled=enabled, observe=observe)
            super().__init__(*args, **kwargs)
        def add(self, *args, **kwargs):
            return private_function(add, shield_select=self.shield_cache.select)(self, *args, **kwargs)
        def verify(self):
            result = super().verify()
            if not self.shield_cache._closed and (self.shield_cache.enabled or self.shield_cache.observe): self.shield_cache.verify()
            return result
    return CachedCapture
