"""Once-per-pose shared invisible cohorts; no renderer or source mutation.

Only existing copies selected by exactly the same cases can join. Unsupported
pieces retain individual complete meshes cached by source/material tuple.
Typed proofs are bounded and released one cohort at a time. Caller closes this
adapter before changing pose/Main or closing its source capture.
"""
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
import time

import numpy as np

from join_probe import FLAGS, OwnedIDs, join_rejections

MAX_RECORD_BYTES = 128*1024**2
TAGS = ("__CAT_Occ_Source", "__CAT_Occ_Loop")
BUILTINS = {"position","material_index",".edge_verts",".corner_vert",".corner_edge",*TAGS}
LAYOUT = {"FLOAT":("value","f4",1),"INT":("value","i4",1),"INT8":("value","i1",1),
    "BOOLEAN":("value","?",1),"FLOAT_VECTOR":("vector","f4",3),"FLOAT2":("vector","f4",2),
    "FLOAT_COLOR":("color","f4",4),"BYTE_COLOR":("color_srgb","f4",4),
    "INT16_2D":("value","i2",2),"INT32_2D":("value","i4",2)}


@dataclass(frozen=True)
class RenderDescriptor:
    key: str
    prototype: object
    facing_anchor: str
    logical_assignments: tuple
    already_baked_coords_and_materials: bool = True


def descriptor_coverage(records, case_descriptors, expected):
    """Verify typed logical coverage without consulting consumed RNA objects."""
    def valid(part):
        return (type(part) is tuple and len(part)==2 and type(part[0]) is str and bool(part[0])
            and type(part[1]) is tuple and all(type(pointer) is int and pointer>=0 for pointer in part[1]))
    if set(case_descriptors)!=set(expected):raise RuntimeError("Descriptor case coverage differs")
    for key,record in records.items():
        if type(record) is not RenderDescriptor:raise RuntimeError("Typed render descriptor required")
        assignments=record.logical_assignments
        if (type(key) is not str or not key or record.key!=key or record.prototype is None
                or type(assignments) is not tuple or not assignments or not all(map(valid,assignments))
                or len(set(assignments))!=len(assignments)
                or record.facing_anchor not in {name for name,_ in assignments}
                or record.already_baked_coords_and_materials is not True):
            raise RuntimeError("Invalid prepared render descriptor")
    used=set()
    for key,ids in case_descriptors.items():
        if type(ids) is not tuple or ids!=tuple(sorted(set(ids))) or set(ids)-set(records):
            raise RuntimeError("Unknown/duplicate/noncanonical render descriptor IDs")
        assignments=[part for descriptor in ids for part in records[descriptor].logical_assignments]
        if (not all(map(valid,expected[key])) or len(assignments)!=len(set(assignments))
                or len(expected[key])!=len(set(expected[key]))
                or set(assignments)!=set(expected[key])):
            raise RuntimeError("Descriptor logical assignment coverage differs: "+key)
        used.update(ids)
    if used!=set(records):raise RuntimeError("Unreferenced render descriptor")
    return True


def digest(array): return hashlib.sha256(np.ascontiguousarray(array)).hexdigest()


def fetch(data, field, dtype, columns=1):
    values = np.empty(len(data)*columns,np.dtype(dtype))
    data.foreach_get(field,values)
    return values.reshape(len(data),columns)


def attribute(attr):
    if attr.data_type not in LAYOUT or attr.domain not in ("POINT","EDGE","FACE","CORNER"):
        raise ValueError("Unsupported native attribute storage: "+attr.name+"/"+attr.data_type+"/"+attr.domain)
    field,dtype,columns = LAYOUT[attr.data_type]
    values = fetch(attr.data,field,dtype,columns)
    if attr.data_type == "BYTE_COLOR":
        if not np.isfinite(values).all() or np.any(values < 0) or np.any(values > 1):
            raise ValueError("Invalid public BYTE_COLOR decoded values")
        values = np.rint(values*255).astype(np.uint8)
    return values


def material_key(case,name):
    return tuple(m.as_pointer() if m else 0 for m in case["slots"][name])


def matrix_key(matrix):
    values=np.asarray(matrix,dtype='<f8')
    if values.shape!=(4,4) or not np.isfinite(values).all():raise ValueError("Finite exact4x4 frame required")
    return values.tobytes()


def plan_hidden(cases, keys):
    if not 1 <= len(keys) <= 74 or len(set(keys)) != len(keys): raise ValueError("Bounded explicit render catalog required")
    hidden = {key:tuple(sorted(n for n in cases[key]["objects"] if cases[key]["groups"][n] != cases[key]["role"])) for key in keys}
    families = tuple(sorted(set(hidden.values())))
    if len(families) > 3: raise ValueError("This prototype is scoped to at most three native hidden sets")
    names = sorted(set().union(*hidden.values()))
    patterns, members = {}, {}
    for name in names:
        patterns[name] = {material_key(cases[key],name) for key in keys if name in hidden[key]}
        members[name] = tuple(index for index,family in enumerate(families) if name in family)
    uses, cohorts = defaultdict(list), defaultdict(list)
    for key in keys:
        for name in hidden[key]: uses[(name,material_key(cases[key],name))].append(key)
    for part,usage in sorted(uses.items()): cohorts[tuple(usage)].append(part)
    assignments = {(hidden[key],tuple((n,material_key(cases[key],n)) for n in hidden[key])) for key in keys}
    return dict(hidden=hidden,families=families,patterns=patterns,members=members,
        part_cohorts=tuple(tuple(value) for _,value in sorted(cohorts.items())),
        source_material_assignments=len(assignments),varying_names=tuple(n for n in names if len(patterns[n]) != 1))


def cohort_rejections(objects, *, allow_hue=False):
    """Retain the frozen policy; optionally admit one inspected pure-color node."""
    if type(allow_hue) is not bool: raise ValueError("Explicit boolean HUE admission required")
    reasons = join_rejections(objects)
    if not allow_hue: return reasons
    for obj in objects:
        for material in obj.data.materials:
            for node in material.node_tree.nodes if material and material.use_nodes else ():
                if node.type != "HUE_SAT": continue
                # Audited standard node has no object/geometry implicit inputs;
                # all original values/links stay in the existing native copy.
                if (node.bl_idname != "ShaderNodeHueSaturation" or node.mute
                        or [(s.name,s.type) for s in node.inputs] != [("Hue","VALUE"),("Saturation","VALUE"),
                            ("Value","VALUE"),("Fac","VALUE"),("Color","RGBA")]
                        or [(s.name,s.type) for s in node.outputs] != [("Color","RGBA")]):
                    return sorted(set(reasons+["Uninspected HUE node layout/state"]))
    return [reason for reason in reasons if reason != "Uninspected shader node: HUE_SAT"]


def normal_features(obj):
    """Read-only diagnostics, not an admission exception or normal repair."""
    mesh=obj.data
    def sharp(name):
        item=mesh.attributes.get(name)
        if item is None:return dict(present=False,true_count=0)
        if item.data_type!="BOOLEAN":return dict(present=True,type=item.data_type,domain=item.domain)
        values=fetch(item.data,"value","?")
        return dict(present=True,type=item.data_type,domain=item.domain,true_count=int(values.sum()),count=len(values))
    custom=mesh.attributes.get("custom_normal")
    return dict(domain=mesh.normals_domain,has_custom_normals=mesh.has_custom_normals,
        custom_storage=dict(type=custom.data_type,domain=custom.domain,count=len(custom.data)) if custom else None,
        sharp_face=sharp("sharp_face"),sharp_edge=sharp("sharp_edge"),
        vertices=len(mesh.vertices),faces=len(mesh.polygons),corners=len(mesh.loops))


def normal_domain_cohorts(cohorts, parts):
    """Retain Blender's normal evaluation domain; never promote POINT to CORNER."""
    result=[]
    for cohort in cohorts:
        groups={}
        for key in cohort:
            domain=parts[key].data.normals_domain
            if domain not in ("POINT","FACE","CORNER"):raise ValueError("Unknown native normal domain")
            groups.setdefault(domain,[]).append(key)
        result.extend(tuple(group) for group in groups.values())
    return tuple(result)


def transform_reasons(matrix):
    linear = np.asarray(matrix,dtype=np.float64)[:3,:3]
    if linear.shape != (3,3) or not np.isfinite(linear).all(): return ["Nonfinite/invalid transform"]
    singular = np.linalg.svd(linear,compute_uv=False)
    if np.linalg.det(linear) <= 0 or singular.min() <= 0: return ["Mirrored/singular transform retained"]
    if not np.allclose(singular,singular[0],rtol=1e-6,atol=0): return ["Nonuniform transform retained"]
    return []


def ray_key(obj):
    values = {name:getattr(obj,name) for name in FLAGS}
    values.update(color=list(obj.color),lightgroup=getattr(obj,"lightgroup",None))
    linking = getattr(obj,"light_linking",None)
    values["light_linking"] = {name:(value.as_pointer() if value else None) for name in
        ("receiver_collection","blocker_collection") for value in [getattr(linking,name,None)]}
    cycles = getattr(obj,"cycles",None)
    values["cycles"] = {}
    for prop in cycles.bl_rna.properties if cycles else ():
        if prop.identifier == "rna_type" or prop.type not in ("BOOLEAN","INT","FLOAT","ENUM","STRING"): continue
        value = getattr(cycles,prop.identifier)
        # Only numeric RNA subclasses expose is_array; strings/enums are scalar.
        values["cycles"][prop.identifier] = list(value) if prop.type in ("BOOLEAN","INT","FLOAT") and prop.is_array else value
    return json.dumps(values,sort_keys=True,allow_nan=False)


def signature(obj, *, slots=None, semantic=None, fields=None):
    """Whole complete-mesh copy proof, including unused geometry and attributes."""
    mesh = obj.data
    mats = list(slots if slots is not None else mesh.materials)
    semantic = semantic or {}
    ids = np.array([semantic.get(m.as_pointer(),m.as_pointer()) if m else 0 for m in mats],np.uint64)
    indices = fetch(mesh.polygons,"material_index","i4")[:,0]
    if len(ids) and len(indices) and (indices.min() < 0 or indices.max() >= len(ids)): raise ValueError("Invalid native face material index")
    result = dict(matrix=digest(np.array(obj.matrix_world)),vertices=digest(fetch(mesh.vertices,"co","f4",3)),
        edges=digest(fetch(mesh.edges,"vertices","i4",2)),loops=digest(fetch(mesh.loops,"vertex_index","i4")),
        loop_edges=digest(fetch(mesh.loops,"edge_index","i4")),
        faces=digest(fetch(mesh.polygons,"loop_start","i4")),face_sizes=digest(fetch(mesh.polygons,"loop_total","i4")),
        normals=digest(fetch(mesh.corner_normals,"vector","f4",3)),materials=digest(ids),
        face_materials=digest(ids[indices] if len(ids) else np.zeros(len(indices),np.uint64)),
        uv_active=mesh.uv_layers.active_index,uv=[(u.name,u.active_render,u.active_clone,digest(fetch(u.data,"uv","f4",2))) for u in mesh.uv_layers],
        attrs={})
    for attr in mesh.attributes:
        if attr.name in BUILTINS or (fields is not None and attr.name not in fields): continue
        values = attribute(attr)
        result["attrs"][attr.name] = (attr.data_type,attr.domain,values.shape,digest(values))
    return result


def schema(mesh):
    uv = {layer.name for layer in mesh.uv_layers}
    return {"uv:"+layer.name:("CORNER","FLOAT2") for layer in mesh.uv_layers} | {
        "attr:"+a.name:(a.domain,a.data_type) for a in mesh.attributes if a.name not in BUILTINS and a.name not in uv}


def canonical_order(keys):
    if keys.ndim != 2 or keys.shape[1] != 2 or not len(keys) or len(keys)%3:
        raise ValueError("Nonempty explicit triangle-corner keys required")
    triangles = keys.reshape(-1,3,2)
    start = triangles[:,:,1].argmin(axis=1)
    indices = np.arange(len(keys)).reshape(-1,3)
    indices = indices[np.arange(len(indices))[:,None],(start[:,None]+np.arange(3))%3]
    ordered = keys[indices].reshape(-1,6)
    order = np.lexsort(tuple(ordered[:,column] for column in range(5,-1,-1)))
    return indices[order].ravel()


class CornerRecords:
    def __init__(self, entries, *, semantic, maximum=MAX_RECORD_BYTES):
        """entries=(object,source ordinal); ordinal=None reads owned proof tags."""
        if type(maximum) is not int or not 0 < maximum <= MAX_RECORD_BYTES: raise ValueError("Bounded typed record budget required")
        self.schema, prepared, count = {}, [], 0
        for obj,ordinal in entries:
            mesh = obj.data; mesh.calc_loop_triangles()
            for name,value in schema(mesh).items():
                if name in self.schema and self.schema[name] != value: raise ValueError("Conflicting typed field schema: "+name)
                self.schema[name] = value
            n = len(mesh.loop_triangles)*3
            prepared.append((obj,ordinal,n)); count += n
        widths = {}
        for name,(domain,kind) in self.schema.items():
            if kind not in LAYOUT: raise ValueError("Unsupported typed field: "+kind)
            _,dtype,columns = LAYOUT[kind]
            widths[name] = (np.dtype("u1" if kind == "BYTE_COLOR" else dtype),columns)
        required = count*(72+sum(dtype.itemsize*columns+1 for dtype,columns in widths.values()))
        if not count or required > maximum: raise ValueError("Typed triangle-corner record exceeds128MiB or is empty")
        self.bytes = required
        self.keys = np.empty((count,2),np.int32)
        self.position, self.normal = np.empty((count,3),np.float64),np.empty((count,3),np.float64)
        self.materials = np.empty(count,np.uint64)
        self.fields = {name:np.zeros((count,columns),dtype) for name,(dtype,columns) in widths.items()}
        self.present = {name:np.zeros(count,np.bool_) for name in widths}
        offset = 0
        for obj,ordinal,n in prepared:
            if not n: continue
            mesh = obj.data; target = slice(offset,offset+n)
            loops = fetch(mesh.loop_triangles,"loops","i4",3).ravel()
            faces = np.repeat(fetch(mesh.loop_triangles,"polygon_index","i4")[:,0],3)
            vertices = fetch(mesh.loops,"vertex_index","i4")[:,0][loops]
            edges = fetch(mesh.loops,"edge_index","i4")[:,0][loops]
            self.keys[target,0] = ordinal if ordinal is not None else attribute(mesh.attributes[TAGS[0]])[faces,0]
            self.keys[target,1] = loops if ordinal is not None else attribute(mesh.attributes[TAGS[1]])[loops,0]
            matrix = np.array(obj.matrix_world,dtype=np.float64)
            self.position[target] = fetch(mesh.vertices,"co","f4",3)[vertices]@matrix[:3,:3].T+matrix[:3,3]
            normal = fetch(mesh.corner_normals,"vector","f4",3)[loops]@np.linalg.inv(matrix[:3,:3])
            normal /= np.linalg.norm(normal,axis=1)[:,None]
            self.normal[target] = normal
            ids = np.array([semantic.get(m.as_pointer(),m.as_pointer()) if m else 0 for m in mesh.materials],np.uint64)
            indices = fetch(mesh.polygons,"material_index","i4")[:,0]
            self.materials[target] = ids[indices[faces]] if len(ids) else 0
            for layer in mesh.uv_layers:
                name = "uv:"+layer.name
                self.fields[name][target] = fetch(layer.data,"uv","f4",2)[loops]; self.present[name][target] = True
            for attr in mesh.attributes:
                name = "attr:"+attr.name
                if name not in self.fields: continue
                index = {"POINT":vertices,"EDGE":edges,"FACE":faces,"CORNER":loops}[attr.domain]
                self.fields[name][target] = attribute(attr)[index]; self.present[name][target] = True
            offset += n
        if not np.isfinite(self.position).all() or not np.isfinite(self.normal).all(): raise ValueError("Nonfinite corner geometry")
        self.order = canonical_order(self.keys)


class GeometryMismatch(RuntimeError):
    def __init__(self,errors,worst,position_atol,normal_atol):
        self.diagnostic=dict(passed=False,maximum_abs_error=errors,worst_corners=worst,
            position_atol=position_atol,normal_atol=normal_atol,exact_fields_checked=True)
        super().__init__("Native join world geometry/normal mismatch: "+str(errors))


def compare_records(reference, candidate, *, position_atol=4e-6, normal_atol=2e-5):
    if reference.keys.shape != candidate.keys.shape: raise RuntimeError("Native join triangle count changed")
    errors, fields, worst = {"position":0.,"normal":0.}, set(), {}
    for offset in range(0,len(reference.order),8192):
        a,b = reference.order[offset:offset+8192],candidate.order[offset:offset+8192]
        if not np.array_equal(reference.keys[a],candidate.keys[b]): raise RuntimeError("Native join triangulation/winding/source identity changed")
        if not np.array_equal(reference.materials[a],candidate.materials[b]): raise RuntimeError("Native join per-face material identity changed")
        for name in errors:
            left,right=getattr(reference,name)[a],getattr(candidate,name)[b]
            delta=np.abs(left-right);maximum=float(np.max(delta))
            if maximum>errors[name]:
                row,component=divmod(int(np.argmax(delta)),3)
                worst[name]=dict(source_loop_key=reference.keys[a[row]].tolist(),component=component,
                    before=left[row].tolist(),after=right[row].tolist(),maximum_abs_error=maximum)
                errors[name]=maximum
        for name,values in reference.fields.items():
            mask = reference.present[name][a]
            if not mask.any(): continue
            if name not in candidate.fields or reference.schema[name] != candidate.schema[name] or not candidate.present[name][b][mask].all():
                raise RuntimeError("Native join lost field: "+name)
            left,right = np.ascontiguousarray(values[a][mask]),np.ascontiguousarray(candidate.fields[name][b][mask])
            if left.dtype != right.dtype or left.shape != right.shape or left.tobytes() != right.tobytes():
                raise RuntimeError("Native join changed exact field: "+name)
            fields.add(name)
    if errors["position"] > position_atol or errors["normal"] > normal_atol: raise GeometryMismatch(errors,worst,position_atol,normal_atol)
    return dict(passed=True,triangles=len(reference.keys)//3,corners=len(reference.keys),maximum_abs_error=errors,
        position_atol=position_atol,normal_atol=normal_atol,exact_fields=sorted(fields),worst_corners=worst,
        winding_and_material_identity_exact=True,typed_bytes=reference.bytes+candidate.bytes,pixel_fidelity_qualified=False)


class _PBR:
    def __init__(self,material,owner): self.original,self.owner = material,owner
    def __getattr__(self,name): return getattr(self.original,name)
    def copy(self): return self.owner.add("materials",self.original.copy())


class OccluderJoin:
    def __init__(self,capture,*,render_keys,bpy,allow_hue=False,diagnostic=None,preserved_ids=None,
                 owner=None,recipe_sink=None):
        from hybrid_batch import _Pool,TILED
        if type(allow_hue) is not bool: raise ValueError("Explicit boolean HUE admission required")
        if diagnostic is not None and not callable(diagnostic):raise ValueError("Optional diagnostic must be callable")
        if recipe_sink is not None and not callable(recipe_sink):raise ValueError("Optional readonly recipe sink must be callable")
        if len(render_keys) != 74 or len(capture.sources) != 170 or len(capture.cases) != 78 or capture.phase is None:
            raise ValueError("This prototype requires the actual full170/78 snapshot and74 render cases")
        self.capture,self.bpy,self.frame = capture,bpy,capture.phase
        self.allow_hue = allow_hue
        self.diagnostic = diagnostic
        self.plan = plan_hidden(capture.cases,tuple(render_keys))
        self.owner = owner if owner is not None else OwnedIDs(bpy,**({"preserved_ids":preserved_ids} if preserved_ids is not None else {}))
        self.recipe_sink=recipe_sink
        self.descriptors,self.semantic,self.cache = {},{},{}
        self.render_descriptors,self.case_descriptors = {},{}
        self.tile_mats,self.mask_mode = {},"native"
        self.coordinates,self.points,self.coordinate_matrices = capture.coordinates,capture.points,capture.coordinate_matrices
        self.coordinate_by_copy = {ob.as_pointer():key for key,(_,ob) in self.coordinates.items()}
        self._tile,self._bake = TILED.tile_material.__get__(self),_Pool._coordinate_attributes.__get__(self)
        self.collection = self.owner.add("collections",bpy.data.collections.new("CAT_Occluder_Join"))
        capture.s.collection.children.link(self.collection)
        self._built = self._closed = False

    def material(self,source): return _PBR(self.capture.material(source),self.owner)

    def _emit(self,stage,details):
        if self.diagnostic is not None:self.diagnostic(dict(details,stage=stage,source_frame=self.frame))

    def _failed(self,details,error):
        try:self._emit('failed',dict(details,error=repr(error),error_notes=list(getattr(error,'__notes__',())),proof=getattr(error,'diagnostic',None)))
        except BaseException as failure:error.add_note('Group diagnostic publication failed: '+repr(failure))

    def _compile_recipe(self,records,ordinals):
        if self.recipe_sink is None:return
        def state():
            return {key:(record.prototype.as_pointer(),record.prototype.data.as_pointer(),
                signature(record.prototype,semantic=self.semantic),ray_key(record.prototype),
                tuple((tag,digest(attribute(record.prototype.data.attributes[tag]))) for tag in TAGS))
                for key,record in records.items()}
        before=state()
        self.recipe_sink(dict(records),dict(ordinals))
        if state()!=before:raise RuntimeError("Readonly join recipe sink changed native prototype fields")

    def _join_common(self,objects,details):
        from mathutils import Matrix
        inputs={obj.as_pointer():obj for obj in objects};pointers=set(inputs)
        if (len(objects)<2 or len(pointers)!=len(objects) or not pointers<=self.owner.owned['objects']
                or any(matrix_key(obj.matrix_world)!=matrix_key(objects[0].matrix_world) for obj in objects)):
            raise RuntimeError('Only exclusively owned exact-common-frame objects may join')
        active=objects[0];active_pointer=active.as_pointer();active_session=getattr(active,'session_uid',None)
        frame=active.matrix_world.copy();self._emit('before_join',dict(details,
            input_object_pointers=sorted(pointers),active_object_pointer=active_pointer));primary=None
        try:
            for obj in objects:obj.matrix_world=Matrix.Identity(4)
            self.bpy.context.view_layer.update()
            with self.bpy.context.temp_override(active_object=objects[0],object=objects[0],
                    selected_objects=objects,selected_editable_objects=objects):
                if not self.bpy.ops.object.join.poll() or self.bpy.ops.object.join('EXEC_DEFAULT',False)!={'FINISHED'}:
                    raise RuntimeError('Native owned occluder join did not finish')
        except BaseException as error:primary=error;raise
        finally:
            failures=[]
            for obj in self.bpy.data.objects:
                pointer=obj.as_pointer()
                if pointer not in inputs:continue
                if inputs[pointer] is not obj:
                    failures.append(('object '+str(pointer),RuntimeError('Owned join input identity changed before frame restoration')))
                    continue
                try:obj.matrix_world=frame
                except BaseException as error:failures.append(('object '+str(pointer),error))
            try:self.bpy.context.view_layer.update()
            except BaseException as error:failures.append(('view layer update',error))
            if failures:
                if primary is None:
                    label,error=failures[0]
                    error.add_note('Owned-frame restoration failed at '+label)
                    for label,other in failures[1:]:error.add_note(label+': '+repr(other))
                    raise error
                for label,error in failures:primary.add_note('Owned-frame restoration failed at '+label+': '+repr(error))
        survivors={obj.as_pointer():obj for obj in self.bpy.data.objects if obj.as_pointer() in pointers}
        if (set(survivors)!={active_pointer} or survivors[active_pointer] is not active
                or getattr(active,'session_uid',None)!=active_session
                or not pointers<=self.owner.owned['objects']):
            raise RuntimeError('Native join input survivor identity/ownership differs')
        # Object.join has ALREADY deleted these exact input IDs. Retire only
        # confirmed absent inputs now: their addresses may be reused by later
        # pool allocations, which must still pass the unchanged client guard.
        consumed=pointers-set(survivors)
        self.owner.owned['objects'].difference_update(consumed)
        self._emit('joined',dict(details,restored_matrix=[list(row) for row in active.matrix_world],
            input_object_pointers=sorted(pointers),active_object_pointer=active_pointer,
            remaining_input_object_pointers=sorted(survivors),retired_consumed_object_pointers=sorted(consumed),
            matrix_restore_max_abs_error=float(np.max(np.abs(np.asarray(active.matrix_world)-np.asarray(frame))))))
        return active

    def _copy(self,name,case,ordinal):
        key = name,material_key(case,name)
        if key in self.cache: return self.cache[key]
        original = self.capture.clones[name]
        obj = self.owner.add("objects",original.copy())
        mesh = self.owner.add("meshes",original.data.copy()); obj.data = mesh
        self.collection.objects.link(obj); obj.hide_render = False; obj.visible_camera = False
        source_fields = {a.name for a in original.data.attributes if a.name not in BUILTINS}
        before = signature(original,slots=case["slots"][name])
        if len(mesh.materials) != len(case["slots"][name]): raise RuntimeError("Native material slot population changed")
        for index,source in enumerate(case["slots"][name]):
            derived = self._tile("occluder",source)[0] if source else None
            mesh.materials[index] = derived
            if derived: self.semantic[derived.as_pointer()] = source.as_pointer()
        for slot in obj.material_slots: slot.link = "DATA"
        self._bake(name,mesh,case)
        after = signature(obj,semantic=self.semantic,fields=source_fields)
        if before != after: raise RuntimeError("Owned complete-mesh copy changed source geometry/UV/normal/material/attributes: "+name)
        if any(mesh.attributes.get(tag) for tag in TAGS): raise RuntimeError("Reserved proof attribute collision")
        mesh.attributes.new(name=TAGS[0],type="INT",domain="FACE").data.foreach_set("value",np.full(len(mesh.polygons),ordinal,np.int32))
        mesh.attributes.new(name=TAGS[1],type="INT",domain="CORNER").data.foreach_set("value",np.arange(len(mesh.loops),dtype=np.int32))
        self.cache[key] = obj
        return obj

    def build(self):
        if self._closed or self._built or self.capture.phase != self.frame: raise RuntimeError("One unchanged pose per occluder adapter required")
        started = time.monotonic(); cases = self.capture.cases
        names = sorted(self.plan["patterns"]); ordinals = {name:i for i,name in enumerate(names)}
        representatives = {(name,mats):next(key for key in self.plan["hidden"] if name in self.plan["hidden"][key]
            and material_key(cases[key],name) == mats) for name in names for mats in self.plan["patterns"][name]}
        parts, reasons, baseline = {},{},dict(vertices=0,triangles=0,meshes=len(representatives))
        for key,case_key in representatives.items():
            name,_ = key; obj = self._copy(name,cases[case_key],ordinals[name]); mesh = obj.data; mesh.calc_loop_triangles()
            baseline["vertices"] += len(mesh.vertices); baseline["triangles"] += len(mesh.loop_triangles)
            parts[key] = obj
            why = transform_reasons(obj.matrix_world)+cohort_rejections([obj],allow_hue=self.allow_hue)
            used_vertices = fetch(mesh.loops,"vertex_index","i4")[:,0]
            used_edges = fetch(mesh.loops,"edge_index","i4")[:,0]
            if (not len(mesh.loop_triangles) or len(np.unique(used_vertices)) != len(mesh.vertices)
                    or len(np.unique(used_edges)) != len(mesh.edges)): why.append("Unused/wire geometry retained individually")
            reasons[key] = why
        self._emit('normal_domain_partition',dict(members=[dict(name=name,materials=list(mats),
            source_ordinal=ordinals[name],normal_features=normal_features(parts[(name,mats)])) for name,mats in parts]))
        frames={key:matrix_key(obj.matrix_world) for key,obj in parts.items() if not reasons[key]}
        joined, consumed, groups, records = {},set(),[],{}
        for cohort in normal_domain_cohorts(self.plan["part_cohorts"],parts):
            eligible = [key for key in cohort if not reasons[key]]
            buckets = []
            for key in eligible:
                for bucket in buckets:
                    if (frames[bucket[0]] == frames[key] and ray_key(parts[bucket[0]]) == ray_key(parts[key])
                            and not cohort_rejections([parts[value] for value in (*bucket,key)],allow_hue=self.allow_hue)):
                        bucket.append(key); break
                else: buckets.append([key])
            for bucket in buckets:
                if len(bucket) < 2: continue
                objects = [parts[key] for key in bucket]
                assignments=tuple(bucket)  # Preserve original identities before the join consumes objects.
                group_id="cohort_"+str(len(groups))
                details=dict(group=group_id,join_strategy='exact_matrix_identity_local_frame',
                    members=[dict(name=name,materials=list(mats),source_ordinal=ordinals[name],
                        matrix=[list(row) for row in parts[(name,mats)].matrix_world],
                        normal_features=normal_features(parts[(name,mats)])) for name,mats in bucket])
                try:
                    if any(obj.as_pointer() not in self.owner.owned["objects"]
                        or obj.data.as_pointer() not in self.owner.owned["meshes"]
                        or obj.data.users != 1 or obj.data.use_fake_user or obj.users != 1
                        or tuple(obj.users_collection) != (self.collection,) for obj in objects):
                        raise RuntimeError("Join inputs are not exclusively owned objects/meshes")
                    reference = CornerRecords([(obj,None) for obj in objects],semantic=self.semantic)
                    input_meshes = [obj.data for obj in objects]
                    counts = (sum(len(obj.data.vertices) for obj in objects),sum(len(obj.data.edges) for obj in objects),
                          sum(len(obj.data.polygons) for obj in objects),sum(len(obj.data.loops) for obj in objects))
                    active = self._join_common(objects,details);mesh=active.data
                    if mesh.as_pointer() not in {value.as_pointer() for value in input_meshes}:
                        raise RuntimeError("Native join created an unclassified mesh ID")
                    if counts != (len(mesh.vertices),len(mesh.edges),len(mesh.polygons),len(mesh.loops)): raise RuntimeError("Native join dropped mesh elements")
                    candidate = CornerRecords([(active,None)],semantic=self.semantic)
                    proof = compare_records(reference,candidate); del reference,candidate
                    orphaned = [value for value in input_meshes if value != mesh]
                    if any(value.users or value.use_fake_user or value.as_pointer() not in self.owner.owned["meshes"]
                       or any(obj.data == value for obj in self.bpy.data.objects) for value in orphaned):
                        raise RuntimeError("Consumed join mesh still has users; refuse removal")
                    pointers = {value.as_pointer() for value in orphaned}
                    if orphaned: self.bpy.data.batch_remove(ids=tuple(orphaned))
                    self.owner.owned["meshes"].difference_update(pointers)
                    for key in bucket: joined[key] = group_id
                    consumed.update(bucket)
                    self.descriptors[group_id] = (active,)
                    records[group_id]=RenderDescriptor(group_id,active,assignments[0][0],assignments)
                    groups.append(dict(id=group_id,names=[name for name,_ in bucket],proof=proof))
                    self._emit('passed',dict(details,proof=proof))
                except BaseException as error:self._failed(details,error);raise
        for key,obj in parts.items():
            if key not in consumed:
                descriptor="piece_"+str(len(self.descriptors))
                self.descriptors[descriptor] = (obj,)
                records[descriptor]=RenderDescriptor(descriptor,obj,key[0],(key,))
        by_key = {key:joined.get(key) for key in parts}
        for descriptor,objects in self.descriptors.items():
            for key,obj in parts.items():
                if key not in consumed and obj is objects[0]: by_key[key] = descriptor
        case_descriptors = {key:sorted({by_key[(name,material_key(cases[key],name))] for name in hidden})
                            for key,hidden in self.plan["hidden"].items()}
        live_meshes = {obj.data.as_pointer():obj.data for value in self.descriptors.values() for obj in value}
        after = dict(meshes=len(live_meshes),vertices=sum(len(mesh.vertices) for mesh in live_meshes.values()),
                     triangles=sum(len(mesh.loop_triangles) for mesh in live_meshes.values()))
        if after["vertices"] != baseline["vertices"] or after["triangles"] != baseline["triangles"]:
            raise RuntimeError("Derived geometry duplicated/dropped across appearances")
        if set(live_meshes) != self.owner.owned["meshes"]: raise RuntimeError("Unexpected retained derived mesh storage")
        # Explicit cold-compile seam: proof tags still identify original domain
        # elements here. A sink may retain plain mappings, never mutate RNA.
        self._compile_recipe(records,ordinals)
        for value in self.descriptors.values():
            for obj in value:
                for name in TAGS:
                    tag = obj.data.attributes.get(name)
                    if tag: obj.data.attributes.remove(tag)
        verified_cases={key:tuple(ids) for key,ids in case_descriptors.items()}
        expected={key:tuple((name,material_key(cases[key],name)) for name in hidden)
                  for key,hidden in self.plan["hidden"].items()}
        descriptor_coverage(records,verified_cases,expected)
        self.render_descriptors,self.case_descriptors=records,verified_cases
        self._built = True
        return dict(complete=True,native_geometry_verified=True,source_frame=self.frame,source_hidden_sets=len(self.plan["families"]),
            source_material_assignments=self.plan["source_material_assignments"],
            unique_source_mesh_material_combinations_before=baseline["meshes"],geometry_before=baseline,geometry_after=after,
            geometry_not_duplicated=True,audited_hue_sat_enabled=self.allow_hue,groups=groups,case_descriptors=case_descriptors,
            joined_cohort_count=len(groups),output_objects={key:[dict(name=obj.name,pointer=obj.as_pointer(),
                mesh=obj.data.as_pointer(),ray_state=ray_key(obj),matrix=[list(row) for row in obj.matrix_world],
                vertices=len(obj.data.vertices),triangles=len(obj.data.loop_triangles)) for obj in value]
                for key,value in self.descriptors.items()},
            retained=[dict(name=key[0],materials=list(key[1]),reasons=reasons[key] or ["No compatible exact-frame cohort"])
                      for key in parts if key not in consumed],seconds=time.monotonic()-started,
            render_calls=0,pool_integrated=False,source_assets_saved=False)

    def close(self, *, preserved_ids=None):
        if self._closed: return dict(complete=True,already_closed=True,remaining_owned_ids=0)
        self.render_descriptors.clear(); self.case_descriptors.clear()
        result = self.owner.close(**({"preserved_ids":preserved_ids} if preserved_ids is not None else {}))
        self.descriptors.clear(); self.cache.clear(); self.tile_mats.clear(); self.semantic.clear()
        self.points,self.coordinate_matrices,self.coordinates,self.capture = {},{},{},None
        self._closed = True
        return result
