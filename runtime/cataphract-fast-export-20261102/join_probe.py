"""Asset-free public mesh-join API proof; never a pool or rendering fallback.

Run only under a committed-source START gate and <=2GiB hard Job. Synthetic
originals stay protected while owned copies are joined. No scene is saved.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KINDS = ("objects", "meshes", "materials", "collections")
CLIENT_KINDS = KINDS+("lights",)
MAX_CLIENT_IDS = 8192
FLAGS = ("hide_render", "visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission",
         "visible_volume_scatter", "visible_shadow", "is_holdout", "is_shadow_catcher", "pass_index")
NODES = {"BSDF_PRINCIPLED","OUTPUT_MATERIAL","TEX_IMAGE","CAMERA","OUTPUT_AOV","MIX","MIX_RGB",
    "SEPARATE_COLOR","MATH","RGBTOBW","TEX_COORD","VECT_MATH","MAP_RANGE","UVMAP","ATTRIBUTE",
    "BSDF_TRANSPARENT","MIX_SHADER","NORMAL_MAP","RGB","VALUE","REROUTE","SEPRGB","COMBINE_COLOR",
    "OBJECT_INFO","NEW_GEOMETRY","MAPPING","FRAME"}
CONTROLS = ("rigid_control", "rigid_rotation", "positive_uniform_scale")
CASES = CONTROLS+("nonuniform",)


def canonical(value):
    return json.dumps(value,sort_keys=True,allow_nan=False,separators=(",", ":"))


def _diagnostic_scalar(value):
    if type(value) is int and not -(2**63)<=value<2**64:return {"type":"int","outside_64bit":True}
    return value if type(value) in (int,bool,type(None)) else {"type":type(value).__name__[:96]}


def _diagnostic_identity(value):
    if value is None:return None
    result={"python_type":type(value).__name__[:96]}
    for name in ("name","use_fake_user","session_uid"):
        try:
            field=getattr(value,name)
            result[name]=field[:128] if type(field) is str else _diagnostic_scalar(field)
        except Exception as error:result[name]={"error":type(error).__name__[:96]}
    return result


def validate_budget(value):
    if type(value) is not int or not 0 < value <= 2*2**30:
        raise RuntimeError("Join API probe requires a positive hard Job cap at most2GiB")
    return value


def material_rejections(material):
    """Conservative first-join policy; explicit original-coordinate baking precedes this boundary."""
    reasons = []
    for node in material.node_tree.nodes if material and material.use_nodes else ():
        if node.type not in NODES: reasons.append("Uninspected shader node: "+node.type)
        linked = [socket for socket in node.outputs if socket.is_linked]
        if node.type in ("GROUP", "SCRIPT"):
            reasons.append("Uninspected nested/script shader")
        if node.type == "TEX_COORD" and any(socket.name != "UV" for socket in linked):
            reasons.append("Generated/Object/other per-object coordinates require audited baking")
        if node.type == "NEW_GEOMETRY" and linked:
            reasons.append("Geometry shader outputs require explicit semantic audit")
        if node.type == "ATTRIBUTE" and (node.attribute_type != "GEOMETRY" or node.attribute_name in
                ("position", "normal", "index", "material_index")):
            reasons.append("Object/instancer or remapped built-in attribute")
        if getattr(node, "from_instancer", False): reasons.append("Instancer-dependent shader")
        if node.type.startswith("TEX_") and node.type not in ("TEX_COORD", "TEX_IMAGE"):
            reasons.append("Uninspected procedural texture coordinate default")
        for socket in getattr(node,"inputs",()):
            if ((node.type == "BSDF_PRINCIPLED" and socket.name == "Subsurface Weight"
                    and (socket.is_linked or socket.default_value != 0))
                    or (node.type == "OUTPUT_MATERIAL" and socket.name in ("Volume","Displacement") and socket.is_linked)):
                reasons.append("Object-local subsurface/volume/displacement semantics require audit")
        if node.type == "OBJECT_INFO":
            for socket in linked:
                if socket.name != "Object Index" or not socket.links:
                    reasons.append("Unmapped ObjectInfo output")
                for link in socket.links:
                    target = link.to_node
                    if (socket.name != "Object Index" or target.type != "MATH"
                            or target.name != "CAT_Tile_Depth_Offset" or target.operation != "SUBTRACT"
                            or link.to_socket != target.inputs[1]):
                        reasons.append("Unmapped ObjectInfo output")
    return sorted(set(reasons))


def join_rejections(objects):
    reasons, schemas, flags, uv_names = [], {}, set(), set()
    for obj in objects:
        if obj.type != "MESH" or obj.parent or len(obj.constraints) or len(obj.modifiers):
            reasons.append("Only evaluated unparented mesh snapshots without modifiers/constraints")
            continue
        flags.add(tuple(getattr(obj, name) for name in FLAGS))
        uv_names.add(tuple(layer.name for layer in obj.data.uv_layers if layer.active_render))
        if any(slot.link != "DATA" for slot in obj.material_slots): reasons.append("Object-linked material slots")
        for attr in obj.data.attributes:
            schema = attr.data_type, attr.domain
            if attr.name in schemas and schemas[attr.name] != schema: reasons.append("Conflicting attribute schema: "+attr.name)
            schemas[attr.name] = schema
        for material in obj.data.materials:
            reasons.extend(material_rejections(material))
            for node in material.node_tree.nodes if material and material.use_nodes else ():
                if node.type == "ATTRIBUTE" and node.attribute_name not in {attr.name for attr in obj.data.attributes}:
                    reasons.append("Missing geometry attribute cannot be assumed object-independent")
                if (node.type in ("UVMAP","NORMAL_MAP") and node.uv_map
                        and node.uv_map not in {layer.name for layer in obj.data.uv_layers}):
                    reasons.append("Named UV source is missing")
    if len(flags) != 1: reasons.append("Per-object ray/holdout/pass flags differ; split groups")
    if len(uv_names) != 1: reasons.append("Active render UV names differ; explicit mapping required")
    return sorted(set(reasons))


class OwnedIDs:
    def __init__(self, bpy, *, allowed_collections=(), preserved_ids=None):
        self.bpy = bpy
        self.allowed_collections = set(allowed_collections)
        self.before = {kind:{item.as_pointer():item.users for item in getattr(bpy.data, kind)} for kind in KINDS}
        self.owned = {kind:set() for kind in KINDS}
        self._client_original = {kind:set(rows) for kind,rows in self.before.items()}
        self._extra_before = {kind:{item.as_pointer():item.users for item in getattr(bpy.data,kind,())}
                              for kind in ("lights","node_groups")}
        self._client_original.update({kind:set(rows) for kind,rows in self._extra_before.items()})
        self._original_ids = {kind:{item.as_pointer():item for item in getattr(bpy.data,kind,())}
                              for kind in (*KINDS,"lights","node_groups")}
        self._client_mode = preserved_ids is not None
        self._initial_clients = {}
        if preserved_ids is not None:
            self._initial_clients = self._clients(preserved_ids, initial=True)

    def _client_failure(self,kind,pointer,item,current,seen,initial):
        """Bounded primitive context at refusal; never alter the admission policy."""
        valid=type(pointer) is int;live=current.get(pointer) if valid else None
        error=RuntimeError("Unknown, aliased, stale or externally pinned client ID")
        error.diagnostic=dict(schema="cat-owned-client-admission/1",stage="client_admission",kind=kind,
            pointer=_diagnostic_scalar(pointer),
            pointer_type=type(pointer).__name__[:96],initial_registration=initial,
            provided=_diagnostic_identity(item),current=_diagnostic_identity(live),pyWrapperMatch=live is item,
            seenInRegistration=valid and pointer in seen,
            pointerInOwnedKinds=[name for name,rows in self.owned.items() if valid and pointer in rows],
            beforeKinds=[name for name,rows in self._client_original.items() if valid and pointer in rows],
            initialClientKinds=[name for name,rows in self._initial_clients.items() if valid and pointer in rows])
        return error

    def _protected_cleanup_failure(self,original,remaining,clients):
        """Error-only primitive diff; the original cleanup guard remains strict."""
        error=RuntimeError("Join cleanup changed protected ID identities/users")
        details=dict(schema="cat-owned-protected-cleanup/1",stage="protected_cleanup_final",
            excluded_registered_client_counts={kind:len(rows) for kind,rows in clients.items()},
            maximum_records=32,kinds={})
        try:
            live={kind:{item.as_pointer():item for item in getattr(self.bpy.data,kind)} for kind in KINDS}
            recorded=0
            for kind in KINDS:
                before,after=original[kind],remaining[kind]
                differences=dict(missing=sorted(before.keys()-after.keys()),new=sorted(after.keys()-before.keys()),
                    users_changed=sorted(p for p in before.keys()&after.keys() if before[p]!=after[p]))
                rows=[]
                for reason,pointers in differences.items():
                    for pointer in pointers[:8]:
                        if recorded>=32:break
                        prior=self._original_ids.get(kind,{}).get(pointer)
                        current=live[kind].get(pointer)
                        rows.append(dict(reason=reason,pointer=_diagnostic_scalar(pointer),
                            expected_users=_diagnostic_scalar(before.get(pointer)),current_users=_diagnostic_scalar(after.get(pointer)),
                            original=_diagnostic_identity(prior),current=_diagnostic_identity(current),
                            pyWrapperMatch=prior is current,
                            pointerInOwnedKinds=[name for name,values in self.owned.items() if pointer in values]))
                        recorded+=1
                counts={reason:len(values) for reason,values in differences.items()}
                details["kinds"][kind]=dict(original_count=len(before),remaining_count=len(after),counts=counts,
                    records=rows,records_truncated=sum(counts.values())>len(rows))
            # Never let diagnostics replace the production failure or retain RNA.
            if len(canonical(details).encode())>65536:raise RuntimeError("Diagnostic byte bound")
        except Exception as failure:
            details=dict(schema="cat-owned-protected-cleanup/1",stage="protected_cleanup_final",
                diagnostic_error=type(failure).__name__[:96])
        error.diagnostic=details
        return error

    def _clients(self, supplied, *, initial=False):
        """Only caller-registered native IDs; never infer clients from Main deltas."""
        if type(supplied) is not dict or set(supplied)-set(CLIENT_KINDS):
            raise RuntimeError("Explicit known client ID kinds required")
        if any(type(rows) is not tuple for rows in supplied.values()) or sum(map(len,supplied.values()))>MAX_CLIENT_IDS:
            raise RuntimeError("Bounded explicit client ID tuples required")
        result={};seen=set();owned=set().union(*self.owned.values())
        for kind,rows in supplied.items():
            current={item.as_pointer():item for item in getattr(self.bpy.data,kind)}
            result[kind]={}
            for item in rows:
                pointer=item.as_pointer()
                if (type(pointer) is not int or pointer<=0 or pointer in seen or pointer in owned
                        or current.get(pointer) is not item or type(current[pointer]) is not type(item)
                        or item.use_fake_user):
                    raise self._client_failure(kind,pointer,item,current,seen,initial)
                if (not initial and pointer in self._client_original.get(kind,())
                        and pointer not in self._initial_clients.get(kind,{})):
                    raise RuntimeError("Cannot reclassify an original native ID as a client")
                seen.add(pointer);result[kind][pointer]=item
        if not initial and any(set(rows)-set(result.get(kind,{})) for kind,rows in self._initial_clients.items()):
            raise RuntimeError("Initial registered client ID is missing")
        return result

    def _client_state(self, clients):
        ids={item for rows in clients.values() for item in rows.values()}
        if not ids:return {}
        incoming=self.bpy.data.user_map(subset=ids)
        if set(incoming)-ids:raise RuntimeError("Unexpected native client user-map target")
        owned=set().union(*self.owned.values());state={};count=0
        for kind,rows in clients.items():
            live={item.as_pointer():item for item in getattr(self.bpy.data,kind)}
            for pointer,item in rows.items():
                if live.get(pointer) is not item:raise RuntimeError("Registered client identity changed")
                references=tuple(sorted((type(user).__name__,user.as_pointer()) for user in incoming.get(item,())))
                count+=len(references)
                if count>131072 or any(pointer in owned for _,pointer in references):
                    raise RuntimeError("Client still has join-owned references or exceeds native reference bound")
                state[(kind,pointer)]=(item.users,references)
        return state

    def _original_identities(self):
        for kind,rows in self._original_ids.items():
            live={item.as_pointer():item for item in getattr(self.bpy.data,kind,())}
            if any(live.get(pointer) is not item or type(live[pointer]) is not type(item)
                   or item.as_pointer()!=pointer for pointer,item in rows.items()):
                raise RuntimeError("Protected native ID identity/type changed: "+kind)

    def add(self, kind, item):
        pointer = item.as_pointer()
        if pointer in self.before[kind] or pointer in self.owned[kind]:
            raise RuntimeError("Join probe allocation aliases an original/owned ID")
        self.owned[kind].add(pointer)
        return item

    def close(self, *, preserved_ids=None):
        data = self.bpy.data
        supplied=preserved_ids if preserved_ids is not None else {
            kind:tuple(rows.values()) for kind,rows in self._initial_clients.items()}
        clients=self._clients(supplied) if preserved_ids is not None or self._initial_clients else {}
        client_before=self._client_state(clients)
        client_mode=self._client_mode or preserved_ids is not None
        if client_mode:
            self._original_identities()
            for kind,before in self._extra_before.items():
                current={item.as_pointer() for item in getattr(data,kind,())}
                if not set(before)<=current or current-set(before)-set(clients.get(kind,{})):
                    raise RuntimeError("Unknown/missing native client-boundary ID: "+kind)
        current = {kind:{item.as_pointer():item for item in getattr(data, kind)} for kind in KINDS}
        for kind in KINDS:
            if (not self.before[kind].keys() <= current[kind].keys()
                    or current[kind].keys() - self.before[kind].keys() - self.owned[kind] - clients.get(kind,{}).keys()):
                raise RuntimeError("Unexpected/missing native ID; preserve join probe IDs")
        live = {kind:[item for pointer,item in current[kind].items() if pointer in self.owned[kind]] for kind in KINDS}
        for obj in live["objects"]:
            if (obj.data.as_pointer() not in self.owned["meshes"] or obj.users != len(obj.users_collection)
                    or any(c.as_pointer() not in self.owned["collections"] | self.allowed_collections for c in obj.users_collection)):
                raise RuntimeError("Owned join object has foreign data/users")
        for mesh in live["meshes"]:
            owners = [obj for obj in data.objects if obj.data == mesh]
            if mesh.use_fake_user or mesh.users != len(owners) or any(obj.as_pointer() not in self.owned["objects"] for obj in owners):
                raise RuntimeError("Owned join mesh has foreign users")
        for material in live["materials"]:
            refs = [(mesh, m) for mesh in data.meshes for m in mesh.materials if m == material]
            if material.use_fake_user or material.users != len(refs) or any(mesh.as_pointer() not in self.owned["meshes"] for mesh,_ in refs):
                raise RuntimeError("Owned join material has foreign users")
        for collection in live["collections"]:
            parents = [c for c in [*(s.collection for s in data.scenes), *data.collections] if collection.name in c.children]
            if (collection.users != len(parents) or len(parents) != 1
                    or any(obj.as_pointer() not in self.owned["objects"] for obj in collection.objects)):
                raise RuntimeError("Owned join collection has foreign users")
        for obj in live["objects"]: data.objects.remove(obj, do_unlink=True)
        for kind in ("meshes", "materials"):
            for item in live[kind]:
                if item.users: raise RuntimeError("Owned ID retained users after dependency removal")
                getattr(data, kind).remove(item, do_unlink=False)
        for collection in live["collections"]:
            self.bpy.context.scene.collection.children.unlink(collection)
            if collection.users: raise RuntimeError("Owned collection retained users")
            data.collections.remove(collection, do_unlink=False)
        after = {kind:{item.as_pointer():item.users for item in getattr(data, kind)} for kind in KINDS}
        original={kind:{pointer:users for pointer,users in rows.items() if pointer not in clients.get(kind,{})}
                  for kind,rows in self.before.items()}
        remaining={kind:{pointer:users for pointer,users in rows.items() if pointer not in clients.get(kind,{})}
                   for kind,rows in after.items()}
        if remaining != original: raise self._protected_cleanup_failure(original,remaining,clients)
        if client_mode:
            self._original_identities()
            for kind,before in self._extra_before.items():
                after={item.as_pointer():item.users for item in getattr(data,kind,())}
                if ({pointer:users for pointer,users in after.items() if pointer not in clients.get(kind,{})}
                        != {pointer:users for pointer,users in before.items() if pointer not in clients.get(kind,{})}):
                    raise RuntimeError("Join cleanup changed protected native client-boundary users: "+kind)
        if self._client_state(clients)!=client_before:raise RuntimeError("Join cleanup changed registered client users/references")
        self.owned = {kind:set() for kind in KINDS}
        self._initial_clients.clear(); self._original_ids.clear()
        result=dict(complete=True, protected_ids_and_users_unchanged=True, remaining_owned_ids=0)
        if clients:result.update(preserved_client_ids={kind:len(rows) for kind,rows in clients.items()},
            preserved_client_users_and_incoming_refs_unchanged=True)
        return result


def corners(objects):
    import numpy as np
    result, triangles = {}, []
    for obj in objects:
        mesh = obj.data; mesh.calc_loop_triangles()
        matrix = np.array(obj.matrix_world, dtype=np.float64)
        normal_matrix = np.linalg.inv(matrix[:3,:3]).T
        for triangle in mesh.loop_triangles:
            face = triangle.polygon_index
            source = int(mesh.attributes["probe_source"].data[face].value)
            tag = int(mesh.attributes["probe_face"].data[face].value)
            keys = []
            for loop in triangle.loops:
                key = str((source,tag,int(mesh.attributes["probe_corner"].data[loop].value)))
                vertex = mesh.loops[loop].vertex_index
                position = matrix[:3,:3]@np.array(mesh.vertices[vertex].co)+matrix[:3,3]
                normal = normal_matrix@np.array(mesh.corner_normals[loop].vector); normal /= np.linalg.norm(normal)
                row = dict(position=position.tolist(),normal=normal.tolist(),
                    uv={layer.name:list(layer.data[loop].uv) for layer in mesh.uv_layers},
                    coordinate=list(mesh.attributes["CAT_Native_Coord_probe"].data[vertex].vector),
                    team=mesh.attributes["sprite_team"].data[face].value,
                    piece=mesh.attributes["piece"].data[face].value,
                    material=mesh.materials[mesh.polygons[face].material_index].as_pointer())
                if key in result and result[key] != row: raise RuntimeError("Corner tag collision")
                result[key] = row; keys.append(key)
            triangles.append(keys)
    return dict(corners=result,triangles=sorted(triangles))


def compare(reference, joined, *, position_atol=4e-6, normal_atol=2e-5):
    import numpy as np
    if any(type(value) not in (int,float) or not np.isfinite(value) or value < 0 for value in (position_atol,normal_atol)):
        raise ValueError("Finite nonnegative explicit comparison tolerances required")
    a,b = reference["corners"],joined["corners"]
    if not a or a.keys() != b.keys() or reference["triangles"] != joined["triangles"]:
        raise RuntimeError("Native join corner identities/triangle winding changed")
    if any(np.shape(row[field]) != (3,) or not np.isfinite(row[field]).all()
           for records in (a,b) for row in records.values() for field in ("position","normal")):
        raise RuntimeError("Finite three-component world corner positions/normals required")
    errors = {field:max(float(np.max(np.abs(np.array(a[k][field])-b[k][field]))) for k in a)
              for field in ("position","normal")}
    exact = all(canonical({k:v for k,v in a[key].items() if k not in errors}) ==
                canonical({k:v for k,v in b[key].items() if k not in errors}) for key in a)
    passed = exact and errors["position"] <= position_atol and errors["normal"] <= normal_atol
    return dict(passed=passed, corners=len(a), triangles=len(reference["triangles"]),
        maximum_abs_error=errors, position_atol=position_atol, normal_atol=normal_atol,
        uv_generic_attributes_and_face_material_identity_exact=exact,
        world_position_and_normal_bits_exact=all(np.array(a[k][f],dtype="<f8").tobytes() ==
            np.array(b[k][f],dtype="<f8").tobytes() for k in a for f in errors),
        normal_sign_preserved=all(float(np.dot(a[k]["normal"],b[k]["normal"])) > 0 for k in a),
        pixel_fidelity_qualified=False)


def original_state(objects):
    return dict(geometry=corners(objects),objects=[dict(pointer=obj.as_pointer(),mesh=obj.data.as_pointer(),
        users=obj.users,mesh_users=obj.data.users,matrix=[list(row) for row in obj.matrix_world],
        flags={name:getattr(obj,name) for name in FLAGS},
        uv_active_index=obj.data.uv_layers.active_index,
        uv_layers=[(v.name,v.active_render,v.active_clone) for v in obj.data.uv_layers],
        attributes=[(v.name,v.domain,v.data_type,len(v.data)) for v in obj.data.attributes],
        materials=[(m.as_pointer(),m.users,m.name,m.use_nodes,
            [(n.name,n.type,n.as_pointer()) for n in m.node_tree.nodes],
            [(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links])
            for m in obj.data.materials]) for obj in objects])


def case_summary(cases, bookends_passed):
    return dict(rigid_control_supported=cases.get("rigid_control",{}).get("supported",False),
        rigid_rotation_supported=cases.get("rigid_rotation",{}).get("supported",False),
        positive_uniform_scale_supported=cases.get("positive_uniform_scale",{}).get("supported",False),
        positive_controls_supported=bookends_passed and all(cases.get(label,{}).get("supported",False) for label in CONTROLS),
        nonuniform_supported=cases.get("nonuniform",{}).get("supported",False),
        native_operator_supported=set(cases) == set(CASES) and all(case.get("native_operator_finished",False) for case in cases.values()),
        native_api_supported=bookends_passed and set(cases) == set(CASES) and all(case["supported"] for case in cases.values()))


def control_matrix(Matrix, label):
    if label not in CASES: raise ValueError("Unknown finite native join case")
    if label == "nonuniform": return None  # Retain the adversarial original-copy matrix.
    matrix = Matrix.Translation((3.,0.,0.))
    if label in ("rigid_rotation","positive_uniform_scale"):
        matrix = matrix@Matrix.Rotation(.37,4,"Z")@Matrix.Rotation(-.23,4,"Y")
    if label == "positive_uniform_scale": matrix = matrix@Matrix.Diagonal((1.75,1.75,1.75,1.))
    return matrix


def _join_case(bpy, sources, collection, before, label):
    from mathutils import Matrix
    owner = OwnedIDs(bpy,allowed_collections=[collection.as_pointer()])
    result, copies, stage = {}, [], "owned_native_copies"
    try:
        for source in sources:
            obj = owner.add("objects",source.copy())
            mesh = owner.add("meshes",source.data.copy()); obj.data = mesh
            collection.objects.link(obj); copies.append(obj)
        result["native_copy_exact"] = canonical(corners(copies)) == canonical(before["geometry"])
        if not result["native_copy_exact"]: raise RuntimeError("Owned copy changed original corner properties")
        matrix = control_matrix(Matrix,label)
        if matrix is not None: copies[1].matrix_world = matrix
        reference = corners(copies)
        result["input_world_matrices"] = [[list(row) for row in obj.matrix_world] for obj in copies]
        stage = "semantic_preflight"
        reasons = join_rejections(copies)
        if reasons: raise RuntimeError("; ".join(reasons))
        stage = "native_public_join"
        with bpy.context.temp_override(active_object=copies[0],object=copies[0],
                selected_objects=copies,selected_editable_objects=copies):
            if not bpy.ops.object.join.poll(): raise RuntimeError("Public object.join poll failed in headless context")
            native = bpy.ops.object.join("EXEC_DEFAULT", False)
        if native != {"FINISHED"}: raise RuntimeError("Public object.join did not finish")
        result["native_operator_finished"] = True
        stage = "native_property_comparison"
        result["proof"] = compare(reference,corners([copies[0]]))
        if not result["proof"]["passed"]: raise RuntimeError("Native join changed required corner properties")
    except BaseException as error:
        result.update(failing_stage=stage,error=repr(error))
    finally:
        try:
            result["cleanup"] = owner.close()
            result["synthetic_originals_exact"] = canonical(original_state(sources)) == canonical(before)
        except BaseException as error:
            result["cleanup_error"] = repr(error)
    result["supported"] = (result.get("proof",{}).get("passed",False)
        and result.get("native_copy_exact",False) and result.get("synthetic_originals_exact",False)
        and result.get("cleanup",{}).get("complete",False) and "error" not in result and "cleanup_error" not in result)
    return result


def _api_probe(bpy):
    from mathutils import Matrix
    outer = OwnedIDs(bpy)
    stage, failure, result, sources = "synthetic_sources", None, {"cases":{}}, []
    selection = {obj.as_pointer():obj.select_get() for obj in bpy.data.objects}
    active = bpy.context.view_layer.objects.active
    active_pointer = active.as_pointer() if active else None
    try:
        collection = outer.add("collections", bpy.data.collections.new("CAT_Join_API"))
        bpy.context.scene.collection.children.link(collection)
        materials = [outer.add("materials", bpy.data.materials.new("CAT_Join_Source_"+str(i))) for i in range(2)]
        for material in materials: material.use_nodes = True
        for i in range(2):
            mesh = outer.add("meshes", bpy.data.meshes.new("CAT_Join_Source"))
            mesh.from_pydata([(0,0,0),(1,0,0),(1,1,0),(0,1,0)],[],[(0,1,2),(0,2,3)])
            for material in materials[::1 if i == 0 else -1]: mesh.materials.append(material)
            for face in mesh.polygons: face.material_index = face.index; face.use_smooth = True
            for name,offset in (("UVMap",0.),("ArtworkUV",.125)):
                layer = mesh.uv_layers.new(name=name)
                for loop in mesh.loops: layer.data[loop.index].uv = (loop.index/8+offset,i/4+offset)
            for name,kind,domain,field,values in (
                ("probe_source","INT","FACE","value",[i,i]),("probe_face","INT","FACE","value",[0,1]),
                ("probe_corner","INT","CORNER","value",list(range(6))),
                ("piece","INT","FACE","value",[10+i,20+i]),("sprite_team","FLOAT","FACE","value",[.25,.75]),
                ("CAT_Native_Coord_probe","FLOAT_VECTOR","POINT","vector",[i+.1*j for j in range(12)])):
                mesh.attributes.new(name=name,type=kind,domain=domain).data.foreach_set(field,values)
            mesh.normals_split_custom_set([(2**-.5,0,2**-.5)]*len(mesh.loops))
            obj = outer.add("objects", bpy.data.objects.new("CAT_Join_Source",mesh)); collection.objects.link(obj)
            obj.matrix_world = Matrix.Translation((i*3.,0.,0.))@Matrix.Diagonal((1. if i == 0 else 2.,1.,1.,1.))
            sources.append(obj)
        before = original_state(sources)
        for label in CASES:
            stage = label
            case = _join_case(bpy,sources,collection,before,label)
            result["cases"][label] = case
            if not case.get("cleanup",{}).get("complete") or not case.get("synthetic_originals_exact"):
                raise RuntimeError("Case cleanup or synthetic-source bookend failed; stop further native mutation")
    except BaseException as error:
        failure = error; result.update(failing_stage=stage,error=repr(error))
    finally:
        try: result["fixture_cleanup"] = outer.close()
        except BaseException as error:
            result["fixture_cleanup_error"] = repr(error)
            if failure is None: failure = error; result["failing_stage"] = "fixture_cleanup"
        current_active = bpy.context.view_layer.objects.active
        result["protected_selection_exact"] = selection == {obj.as_pointer():obj.select_get() for obj in bpy.data.objects}
        result["protected_active_exact"] = active_pointer == (current_active.as_pointer() if current_active else None)
        if not result["protected_selection_exact"] or not result["protected_active_exact"]:
            result.setdefault("failing_stage","protected_context_bookend")
            result.setdefault("error","Native join changed protected selection or active object")
    cases = result["cases"]
    result.update(case_summary(cases, failure is None and result["protected_selection_exact"]
        and result["protected_active_exact"] and result.get("fixture_cleanup",{}).get("complete",False)))
    for label,case in cases.items():
        if not case["supported"]:
            result.setdefault("failing_stage",label+"."+case.get("failing_stage","source_bookend_or_cleanup"))
            result.setdefault("error",case.get("error",case.get("cleanup_error","Synthetic source bookend changed")))
    result.update(
        material_policy_scope="Finite rejection checks; not a universal asset/shader admission classifier",
        no_assets=True,no_render=True,render_calls=0,pool_integrated=False)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token","out"): parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--source-ref",required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0,str(HERE)); import assembly_probe
    sources = assembly_probe.committed_sources(args.source_ref)
    path = Path(__file__).resolve(); raw = path.read_bytes(); relative = path.relative_to(ROOT).as_posix()
    canonical = subprocess.check_output(["git","-C",str(ROOT),"show",args.source_ref+":"+relative],creationflags=subprocess.CREATE_NO_WINDOW)
    if raw.replace(b"\r\n",b"\n") != canonical: raise RuntimeError("Uncommitted native join probe")
    budget = validate_budget(assembly_probe.await_budget(args.start_token))
    out = args.out.resolve(); work = (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    if out == work or not out.is_relative_to(work): raise ValueError("Owned join probe output required")
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise ValueError("Preserve prior native evidence; use empty output")
    import bpy
    result = _api_probe(bpy)
    result.update(source_ref=args.source_ref,job_limit_bytes=budget,source_files=sources,
                  probe_sha256=hashlib.sha256(raw).hexdigest())
    (out/"API_PROBE.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    if assembly_probe.committed_sources(args.source_ref) != sources or path.read_bytes() != raw:
        raise RuntimeError("Native join probe source binding changed")
    if not result["native_api_supported"]: raise RuntimeError("Native join contract not preserved; see API_PROBE.json")
    (out/"NATIVE_COMPLETE.json").write_text(json.dumps(dict(native_api_supported=True,no_assets=True,
        render_calls=0,pool_integrated=False,api_probe_sha256=hashlib.sha256((out/"API_PROBE.json").read_bytes()).hexdigest())),encoding="utf-8")


if __name__ == "__main__": main()
