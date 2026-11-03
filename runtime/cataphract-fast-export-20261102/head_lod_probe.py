"""Finite derived head-armor LOD effect; editable sources and defaults stay intact.

Only a camera-hidden horse_Bay head mesh changes. This experiment does not
decimate, bake normals, change motion, or qualify sprite quality/performance.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import variant_field_probe as parent  # stdlib only; native imports remain behind START.

CASE="horse_Bay"
FACES=(0,2,4,6)
TARGET="Cataphract_R9_Joined_Poll_Face_Armor"
MAX_DIAGNOSTIC_RAW=64*2**20
HEAD_UV="Fitted_armor_lamellae"
EFFECT_SCOPE="Combined derived LOD and measured copy roundoff; not an isolated LOD causal measurement"


def uv_bindings(mesh):
    return dict(active_index=mesh.uv_layers.active_index,layers=[dict(name=layer.name,
        active_render=bool(layer.active_render),active_clone=bool(layer.active_clone)) for layer in mesh.uv_layers])


def prove_head_uv_material(material):
    """Closed current-head graph proof; no implicit texture coordinate defaults."""
    from variant_materials import material_state
    allowed={"BSDF_PRINCIPLED","OUTPUT_MATERIAL","TEX_IMAGE","NORMAL_MAP","HUE_SAT","MIX_RGB",
        "MAP_RANGE","UVMAP","VECT_MATH","CAMERA","OUTPUT_AOV","MATH","OBJECT_INFO","RGBTOBW","RGB","VALUE","REROUTE"}
    if material is None or not material.use_nodes or material.node_tree is None:
        raise RuntimeError("Original head requires an explicit UV node graph")
    nodes=list(material.node_tree.nodes)
    if not 1<=len(nodes)<=64 or any(node.type not in allowed for node in nodes):
        raise RuntimeError("Head experiment refuses unknown, Generated, group or procedural graph nodes")
    def trace(socket,seen=()):
        if not socket.is_linked or len(socket.links)!=1:raise RuntimeError("Head image vectors require one explicit UV link")
        link=socket.links[0];node=link.from_node;pointer=node.as_pointer()
        if pointer in seen or len(seen)>=8:raise RuntimeError("Head UV graph cycle/depth unsupported")
        row=dict(node=node.name,type=node.type,output=link.from_socket.name)
        if node.type=="UVMAP":
            if node.uv_map!=HEAD_UV or node.from_instancer or link.from_socket.name!="UV":
                raise RuntimeError("Exact original Fitted head UV binding required")
            return [row]
        if node.type=="REROUTE":return [row]+trace(node.inputs[0],(*seen,pointer))
        if node.type=="VECT_MATH" and node.operation=="MULTIPLY" and link.from_socket.name=="Vector":
            if any(value.is_linked for value in list(node.inputs)[1:]):raise RuntimeError("Only constant head UV repeat multipliers supported")
            values=list(node.inputs[1].default_value)
            json.dumps(values,allow_nan=False);row["constant_multiplier"]=values
            return [row]+trace(node.inputs[0],(*seen,pointer))
        raise RuntimeError("Head image vector depends on unsupported coordinates: "+node.type)
    images=[node for node in nodes if node.type=="TEX_IMAGE"]
    if len(images)!=4:raise RuntimeError("Exact four original head image textures required")
    paths=[dict(image=node.name,path=trace(node.inputs["Vector"])) for node in images]
    normals=[node for node in nodes if node.type=="NORMAL_MAP"]
    if len(normals)!=1 or normals[0].space!="TANGENT" or normals[0].uv_map!=HEAD_UV:
        raise RuntimeError("Original tangent normal-map UV binding required")
    return dict(verified=True,generated_dependency=False,uv_map=HEAD_UV,material=material.name,
        graph_sha256=parent.digest(material_state(material)),image_vector_paths=paths)


def experimental_copy_preconditions(reference,copied,diagnostics,*,matrix_exact,world_points_exact,uv_binding_exact,shader_proof):
    """Head-specific experiment admission, separate from failed copy identity."""
    if matrix_exact is not True or world_points_exact is not True or uv_binding_exact is not True:
        raise RuntimeError("Head experiment requires exact world/matrix/UV bindings")
    if (shader_proof.get("verified") is not True or shader_proof.get("generated_dependency") is not False
            or shader_proof.get("uv_map")!=HEAD_UV or not shader_proof.get("materials")
            or any(row.get("verified") is not True or row.get("generated_dependency") is not False
                or row.get("uv_map")!=HEAD_UV for row in shader_proof["materials"])):
        raise RuntimeError("Live effective head shader must prove explicit UV without Generated")
    def geometry(record):
        value=copy.deepcopy(record)
        if value["vertices"]["count"]!=36670 or value["triangles"]["count"]!=72728:
            raise RuntimeError("Exact full head geometry required")
        uv=value["attributes"][HEAD_UV]
        field=uv["fields"]["vector"]
        if (uv["type"]!="FLOAT2" or uv["domain"]!="CORNER"
                or (field["count"],field["width"],field["dtype"])!=(145456,2,"float32")):
            raise RuntimeError("Exact original float32 head UV layout required")
        field.pop("sha256")
        for key in ("texspace_location","texspace_size"):
            values=value["settings"].pop(key)
            if len(values)!=3:raise RuntimeError("Exact three-component texspace required")
            json.dumps(values,allow_nan=False)
        return value
    if geometry(reference)!=geometry(copied):raise RuntimeError("Head experiment rejects changed geometry/normals/other attributes")
    aliases={"attributes/"+HEAD_UV+"/vector","uv/0/"+HEAD_UV}
    rows=diagnostics.get("changed_raw_fields",[])
    hashes_differ=reference["attributes"][HEAD_UV]["fields"]["vector"]["sha256"]!=copied["attributes"][HEAD_UV]["fields"]["vector"]["sha256"]
    if len(rows)!=(2 if hashes_differ else 0) or {row["path"] for row in rows}!=(aliases if hashes_differ else set()):
        raise RuntimeError("Only the measured duplicated head UV field may differ")
    for row in rows:
        for side,record in (("before",reference),("after",copied)):
            value=row[side]
            if (value["shape"]!=[145456,2] or value["dtype"]!="float32" or value["bytes"]!=1163648
                    or value["sha256"]!=record["attributes"][HEAD_UV]["fields"]["vector"]["sha256"]):
                raise RuntimeError("UV roundoff diagnostic layout/hash differs")
        for key,limit in (("value_changes",290912),("byte_changes",1163648),("maximum_finite_ulp",1)):
            if type(row[key]) is not int or not 0<=row[key]<=limit:raise RuntimeError("Head UV roundoff count/layout or per-value ULP failed")
        if (row["same_layout"] is not True or type(row["finite_pairs"]) is not int or row["finite_pairs"]!=290912
                or type(row["nonfinite_pattern_changes"]) is not int or row["nonfinite_pattern_changes"]!=0
                or type(row["maximum_absolute"]) not in (int,float) or not math.isfinite(row["maximum_absolute"])
                or row["maximum_absolute"]<0):
            raise RuntimeError("Head UV finite roundoff diagnostic failed")
    exact=reference==copied
    return dict(experimental_admission=True,baseline_copy_bit_exact=exact,copy_identity_qualified=exact,
        uv_roundoff=rows,uv_roundoff_threshold="At most1ULP per finite corresponding float32 UV value; experimental admission, not a library guarantee. Changed counts and absolute differences are telemetry.",
        shader_proof=shader_proof,effect_scope=EFFECT_SCOPE,quality_equivalence_verified=False)


def receipt_differences(before,after,path=""):
    """Bounded plain field paths, including metadata rather than inferred UV errors."""
    if type(before) is not type(after):
        return [dict(path=path,before=before,after=after,before_type=type(before).__name__,after_type=type(after).__name__)]
    if type(before) is type(after) and isinstance(before,dict):
        rows=[]
        for key in sorted(before.keys()|after.keys()):
            if key not in before or key not in after:
                rows.append(dict(path=path+"/"+str(key),before=before.get(key),after=after.get(key),
                    before_present=key in before,after_present=key in after))
            else:rows.extend(receipt_differences(before[key],after[key],path+"/"+str(key)))
        return rows
    if type(before) is type(after) and isinstance(before,list) and len(before)==len(after):
        rows=[]
        for index,(left,right) in enumerate(zip(before,after)):
            rows.extend(receipt_differences(left,right,path+"/"+str(index)))
        return rows
    return [] if before==after else [dict(path=path,before=before,after=after)]


def array_pair_stats(before,after,np):
    def record(value):
        return dict(shape=list(value.shape),dtype=str(value.dtype),bytes=int(value.nbytes),
            sha256=hashlib.sha256(value.tobytes()).hexdigest())
    row=dict(before=record(before),after=record(after),same_layout=before.shape==after.shape and before.dtype==after.dtype)
    if not row["same_layout"]:return row
    row["byte_changes"]=int(np.count_nonzero(np.frombuffer(before.tobytes(),np.uint8)!=np.frombuffer(after.tobytes(),np.uint8)))
    row["value_changes"]=int(np.count_nonzero(before!=after))
    if before.dtype.kind=="f":
        finite=np.isfinite(before)&np.isfinite(after)
        row["finite_pairs"]=int(finite.sum());row["nonfinite_pattern_changes"]=int(np.count_nonzero(np.isfinite(before)!=np.isfinite(after)))
        if finite.any():
            delta=np.abs(before[finite].astype(np.float64)-after[finite].astype(np.float64))
            row["maximum_absolute"]=float(delta.max());row["mean_absolute"]=float(delta.mean())
            unsigned=np.dtype("u"+str(before.dtype.itemsize));sign=1<<(8*before.dtype.itemsize-1)
            def ordered(value):
                bits=value[finite].view(unsigned)
                return np.where(bits&sign,~bits,bits|sign).astype(np.uint64)
            left,right=ordered(before),ordered(after)
            distance=np.where(left>=right,left-right,right-left)
            row["maximum_finite_ulp"]=int(distance.max())
            row["ulp_definition"]="Ordered IEEE bit-pattern distance; signed zero remains distinguishable"
    return row


def mesh_field_arrays(mesh,np):
    """Read the same bounded numeric fields as the strict receipt; no RNA writes."""
    arrays={};retained=0
    def field(path,collection,key,width=1,dtype=None):
        nonlocal retained
        dtype=np.dtype(dtype or np.float32);size=len(collection)*width*dtype.itemsize
        if size>16*2**20 or retained+size>MAX_DIAGNOSTIC_RAW//2 or len(arrays)>=128:
            raise RuntimeError("Head numeric diagnostic field budget exceeded")
        value=np.empty((len(collection),width),dtype) if width>1 else np.empty(len(collection),dtype)
        collection.foreach_get(key,value.ravel());arrays[path]=value;retained+=size
    field("vertices",mesh.vertices,"co",3)
    field("edges",mesh.edges,"vertices",2,np.int32)
    field("loops",mesh.loops,"vertex_index",dtype=np.int32)
    for key,dtype in (("loop_start",np.int32),("loop_total",np.int32),("material_index",np.int32),("use_smooth",np.bool_)):
        field("polygons/"+key,mesh.polygons,key,dtype=dtype)
    mesh.calc_loop_triangles()
    field("triangles",mesh.loop_triangles,"vertices",3,np.int32)
    field("triangle_loops",mesh.loop_triangles,"loops",3,np.int32)
    field("corner_normals",mesh.corner_normals,"vector",3)
    for index,layer in enumerate(mesh.uv_layers):field("uv/"+str(index)+"/"+layer.name,layer.data,"uv",2)
    for attribute in mesh.attributes:
        if not len(attribute.data):continue
        for prop in attribute.data[0].bl_rna.properties:
            if prop.identifier=="rna_type" or prop.type not in ("BOOLEAN","INT","FLOAT"):continue
            width=prop.array_length if prop.is_array else 1
            if not 1<=width<=16:raise RuntimeError("Unsupported diagnostic attribute width")
            field("attributes/"+attribute.name+"/"+prop.identifier,attribute.data,prop.identifier,width,
                {"BOOLEAN":np.bool_,"INT":np.int32,"FLOAT":np.float32}[prop.type])
    return arrays


def mesh_pair_diagnostics(reference,current,np,out,label,*,receipts=None,reference_fields=None,current_fields=None):
    """Archive actual changed arrays and initial receipts before a failing guard."""
    allowed={"unchanged_copy"}|{f"prepared_{role}_{i}" for role in ("reference","candidate") for i in range(1,17)}
    if label not in allowed:raise ValueError("Named finite diagnostic label required")
    out=Path(out);metadata=out/(label+"_mesh_pair.json");archive=out/(label+"_changed_fields.npz")
    if metadata.exists() or archive.exists():raise FileExistsError("Preserve prior mesh diagnostic evidence")
    before,after=receipts or (parent.mesh_receipt(reference,np),parent.mesh_receipt(current,np))
    changes=receipt_differences(before,after)
    if len(changes)>1024:raise RuntimeError("Head receipt difference capacity exceeded")
    left=mesh_field_arrays(reference,np) if reference_fields is None else reference_fields
    right=mesh_field_arrays(current,np) if current_fields is None else current_fields
    rows=[];retained={};raw_bytes=0
    for path in sorted(left.keys()|right.keys()):
        a,b=left.get(path),right.get(path)
        if a is not None and b is not None and a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes():continue
        row=dict(path=path)
        if a is not None and b is not None:row.update(array_pair_stats(a,b,np))
        else:row["missing_side"]="before" if a is None else "after"
        for side,value in (("before",a),("after",b)):
            if value is None:continue
            raw_bytes+=value.nbytes
            if raw_bytes>MAX_DIAGNOSTIC_RAW:raise RuntimeError("Paired raw head diagnostic exceeds64MiB")
            key="field"+str(len(rows))+"_"+side;retained[key]=value;row[side+"_array"]=key
        rows.append(row)
    if retained:
        with archive.open("xb") as stream:np.savez_compressed(stream,**retained)
    result=dict(initial_receipt_equal=before==after,changed_receipt_fields=changes,changed_raw_fields=rows,
        initial_reference_receipt=before,initial_copied_receipt=after,
        receipts_after_raw_reads=dict(reference=parent.mesh_receipt(reference,np) if reference_fields is None else before,
            copied=parent.mesh_receipt(current,np)),reference_fields_source="live_mesh" if reference_fields is None else "frozen_prepared_fields",
        archive=archive.name if retained else None,raw_bytes=int(raw_bytes),
        archive_sha256=file_sha(archive) if retained else None,strict_gate_unchanged=True,
        limits="Float RNA arrays retain float32; world-coordinate evidence is separately float64. Metadata-only changes do not imply changed UVs/normals.")
    raw=json.dumps(result,indent=2,allow_nan=False)
    if len(raw.encode())>512*1024:raise RuntimeError("Head diagnostic metadata exceeds512KiB")
    metadata.write_text(raw,encoding="utf-8")
    return dict(file=metadata.name,sha256=file_sha(metadata),archive=result["archive"],archive_sha256=result["archive_sha256"],
        changed_receipt_paths=[r["path"] for r in changes],changed_raw_paths=[r["path"] for r in rows],
        changed_raw_fields=rows,changed_receipt_fields=changes)


def capture_prepared_mesh(mesh,np,out,label):
    """Retain the exact prepared typed baseline before any later DATA binding."""
    if label not in ("reference","candidate"):raise ValueError("Named prepared head role required")
    out=Path(out);archive=out/(label+"_prepared_fields.npz");path=out/(label+"_prepared_mesh.json")
    if archive.exists() or path.exists():raise FileExistsError("Preserve prepared mesh evidence")
    receipt=parent.mesh_receipt(mesh,np);fields=mesh_field_arrays(mesh,np)
    if sum(value.nbytes for value in fields.values())>MAX_DIAGNOSTIC_RAW//2:raise RuntimeError("Prepared head raw field bound exceeded")
    arrays={};mapping={}
    for index,(name,value) in enumerate(sorted(fields.items())):
        value=value.copy();value.flags.writeable=False;fields[name]=value
        key="field"+str(index);arrays[key]=value;mapping[name]=key
    with archive.open("xb") as stream:np.savez_compressed(stream,**arrays)
    binding=uv_bindings(mesh)
    artifact=dict(file=path.name,archive=archive.name,archive_sha256=file_sha(archive),receipt=receipt,
        uv_bindings=binding,arrays=mapping,raw_bytes=sum(int(v.nbytes) for v in fields.values()))
    path.write_text(json.dumps(artifact,indent=2,allow_nan=False),encoding="utf-8")
    return dict(receipt=receipt,fields=fields,uv_bindings=binding,artifact=artifact)


def inspect_prepared_mesh(state,mesh,np,out,label,*,shader_proof,source_guard):
    """Retain a mismatch, then classify only shader-unused AUTO texspace scalars."""
    if label not in {f"prepared_{role}_{i}" for role in ("reference","candidate") for i in range(1,17)}:
        raise ValueError("Named finite prepared inspection label required")
    current=parent.mesh_receipt(mesh,np);binding=uv_bindings(mesh)
    changes=receipt_differences(state["receipt"],current)
    graph_ok=(shader_proof.get("verified") is True and shader_proof.get("generated_dependency") is False
        and shader_proof.get("uv_map")==HEAD_UV and bool(shader_proof.get("materials"))
        and all(row.get("verified") is True and row.get("generated_dependency") is False
            and row.get("uv_map")==HEAD_UV for row in shader_proof["materials"]))
    source_error=None
    try:source_guard()
    except BaseException as error:source_error=repr(error)
    if not changes and binding==state["uv_bindings"] and graph_ok and source_error is None:
        return dict(changed=False,typed_fields_exact=True,metadata_advisory=False,source_exact=True)
    fields=mesh_field_arrays(mesh,np)
    diagnostic=mesh_pair_diagnostics(None,mesh,np,out,label,receipts=(state["receipt"],current),
        reference_fields=state["fields"],current_fields=fields)
    typed_exact=(state["fields"].keys()==fields.keys() and all(
        before.dtype==fields[name].dtype and before.shape==fields[name].shape and before.tobytes()==fields[name].tobytes()
        for name,before in state["fields"].items()))
    if source_error is None:
        try:source_guard()
        except BaseException as error:source_error=repr(error)
    allowed={f"/settings/{field}/{i}" for field in ("texspace_location","texspace_size") for i in range(3)}
    auto=(state["receipt"]["settings"].get("use_auto_texspace") is True and current["settings"].get("use_auto_texspace") is True)
    finite=all(len(receipt["settings"][field])==3 and all(type(v) in (int,float) and math.isfinite(v)
        for v in receipt["settings"][field]) for receipt in (state["receipt"],current)
        for field in ("texspace_location","texspace_size"))
    advisory=(bool(changes) and {row["path"] for row in changes}<=allowed and auto and finite and typed_exact
        and binding==state["uv_bindings"] and graph_ok and source_error is None)
    observation=dict(changed=bool(changes) or binding!=state["uv_bindings"],changed_paths=[row["path"] for row in changes],typed_fields_exact=typed_exact,
        metadata_advisory=advisory,source_exact=source_error is None,source_error=source_error,
        exact_uv_bindings=binding==state["uv_bindings"],uv_bindings_before=state["uv_bindings"],uv_bindings_after=binding,
        live_explicit_uv_shader=graph_ok,diagnostic=diagnostic,prepared_artifact=state["artifact"]["file"],
        quality_equivalence_verified=False,limits="Only derived AUTO texspace scalars may be advisory; prepared typed evidence remains immutable")
    path=Path(out)/(label+"_observation.json")
    path.write_text(json.dumps(observation,indent=2,allow_nan=False),encoding="utf-8")
    if not advisory:raise RuntimeError("Prepared head typed/binding/source/shader guard failed; inspect "+path.name)
    return observation


def modifier_state(obj,*,identities=False):
    """Observe writable modifier settings; never copy RNA properties generically."""
    result=[]
    for modifier in obj.modifiers:
        row=dict(name=modifier.name,type=modifier.type,settings={})
        if identities:row["pointer"]=modifier.as_pointer()
        for prop in modifier.bl_rna.properties:
            if prop.identifier=="rna_type" or prop.is_readonly:continue
            value=getattr(modifier,prop.identifier)
            if prop.type=="POINTER":
                value=value.as_pointer() if value is not None else 0
            elif prop.type in ("BOOLEAN","INT","FLOAT","STRING","ENUM"):
                if getattr(prop,"is_array",False):value=list(value)
                elif isinstance(value,set):value=sorted(value)
            else:raise RuntimeError("Unsupported writable modifier property: "+modifier.name+"."+prop.identifier)
            json.dumps(value,allow_nan=False)
            row["settings"][prop.identifier]=value
        result.append(row)
    return result


def eligible_simple(obj):
    mods=list(obj.modifiers)
    if (obj.type!="MESH" or obj.data.shape_keys is not None
            or [m.type for m in mods]!=["ARMATURE","SUBSURF","SOLIDIFY"]
            or any(m.show_viewport is not True or m.show_render is not True for m in mods)):
        raise RuntimeError("Expected enabled ARMATURE/SUBSURF/SOLIDIFY source head stack without shape keys")
    arm,sub,shell=mods
    if (arm.object is None or sub.subdivision_type!="SIMPLE" or sub.levels!=1 or sub.render_levels!=1
            or abs(shell.thickness-.005)>1e-8 or shell.offset!=0):
        raise RuntimeError("Actual head requires original rig, SIMPLE level1 and centered5mm shell; no alternative LOD")
    return 1


def world_points(mesh,matrix,np):
    points=np.empty((len(mesh.vertices),3),np.float64)
    mesh.vertices.foreach_get("co",points.ravel())
    transform=np.asarray(matrix,dtype=np.float64)
    if transform.shape!=(4,4) or not np.isfinite(transform).all():raise RuntimeError("Finite native transform required")
    return points@transform[:3,:3].T+transform[:3,3]


class HeadCopy:
    """Own the evaluation object/data and transfer only the final derived mesh."""
    def __init__(self,cap,bpy,np,*,out=None):
        self.cap,self.bpy,self.np=cap,bpy,np
        self.source=cap.sources[TARGET]
        self.object=self.base_mesh=self.probe_mesh=self.candidate=None
        self.original_objects={o.as_pointer() for o in bpy.data.objects}
        self.original_meshes={m.as_pointer() for m in bpy.data.meshes}
        self.before=self.source_state()
        self.out=Path(out) if out is not None else None
        self.proof=dict(stage="source_frozen",source_before=self.before)

    def checkpoint(self,stage,**details):
        self.proof.update(stage=stage,**details)
        if self.out is not None:
            path=self.out/"DERIVATION_PROOF.json";pending=path.with_suffix(".pending")
            raw=json.dumps(self.proof,indent=2,allow_nan=False)
            if len(raw.encode())>512*1024:raise RuntimeError("Head derivation proof exceeds512KiB")
            pending.write_text(raw,encoding="utf-8");pending.replace(path)

    def source_state(self):
        ob=self.source
        return dict(object=ob.as_pointer(),data=ob.data.as_pointer(),
            modifiers=modifier_state(ob,identities=True),mesh=parent.mesh_receipt(ob.data,self.np),
            matrix=[list(row) for row in ob.matrix_world],parent=ob.parent.as_pointer() if ob.parent else 0,
            parent_type=ob.parent_type,parent_bone=ob.parent_bone,
            data_materials=[m.as_pointer() if m else 0 for m in ob.data.materials],
            material_slots=[(slot.link,slot.material.as_pointer() if slot.material else 0) for slot in ob.material_slots],
            constraints=[(c.name,c.type,c.as_pointer()) for c in ob.constraints],
            hide_render=ob.hide_render,hide_viewport=ob.hide_viewport)

    def assert_source(self):
        if self.source_state()!=self.before:raise RuntimeError("Original head source mesh/modifiers/binding changed")

    def admit_copy(self,reference,receipt,mesh,diagnostics):
        """Default remains the original strict copy-identity control."""
        if parent.base_geometry(receipt)!=parent.base_geometry(reference):
            raise RuntimeError("Unchanged owned source evaluation differs from full native snapshot, including normals/UVs")
        return dict(baseline_copy_bit_exact=True,copy_identity_qualified=True,experimental_admission=False)

    def _new_owned_mesh(self,attribute,mesh):
        setattr(self,attribute,mesh)  # Register before every fallible ownership check.
        pointer=mesh.as_pointer()
        if (pointer in self.original_meshes or mesh.users!=0 or mesh.use_fake_user
                or pointer not in {m.as_pointer() for m in self.bpy.data.meshes}):
            raise RuntimeError("Derived head must own a new unused mesh")
        return mesh

    def _evaluate(self,attribute):
        self.bpy.context.view_layer.update()
        graph=self.bpy.context.evaluated_depsgraph_get()
        evaluated=self.object.evaluated_get(graph)
        mesh=self.bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=graph)
        self._new_owned_mesh(attribute,mesh)
        matrix=self.np.asarray(evaluated.matrix_world,dtype=self.np.float64)
        expected=self.np.asarray(self.cap.clones[TARGET].matrix_world,dtype=self.np.float64)
        self.checkpoint(attribute+"_evaluated",evaluation_matrix=matrix.tolist(),reference_matrix=expected.tolist(),
            evaluation_matrix_equal=bool(self.np.array_equal(matrix,expected)))
        if not self.np.array_equal(matrix,expected):raise RuntimeError("Derived head local basis differs from original snapshot")
        return mesh,world_points(mesh,matrix,self.np)

    def build(self):
        if any(x is not None for x in (self.object,self.base_mesh,self.probe_mesh,self.candidate)):
            raise RuntimeError("Head derivation is single-use")
        index=eligible_simple(self.source)
        source_settings=modifier_state(self.source)
        self.checkpoint("source_eligible",source_stack=source_settings,modifier_index=index)
        self.object=self.source.copy()  # Own immediately, including an unlinked partial copy.
        if self.object.as_pointer() in self.original_objects:raise RuntimeError("Head object copy aliases a protected source")
        self.base_mesh=self.source.data.copy()
        if (self.base_mesh.as_pointer() in self.original_meshes or self.base_mesh.users!=0
                or self.base_mesh.use_fake_user):raise RuntimeError("Head source mesh copy ownership is not exclusive")
        self.object.data=self.base_mesh
        if modifier_state(self.object)!=source_settings:raise RuntimeError("Copied modifier settings differ before LOD")
        self.object.hide_render=True;self.object.hide_viewport=False
        self.cap.s.collection.objects.link(self.object);self.object.hide_set(False)
        self.assert_source()
        mesh,points=self._evaluate("probe_mesh")
        reference=parent.mesh_receipt(self.cap.clones[TARGET].data,self.np)
        receipt=parent.mesh_receipt(mesh,self.np)
        self.checkpoint("unchanged_copy_read",reference_geometry=reference,owned_reference_geometry=receipt,
            baseline_copy_bit_exact=parent.base_geometry(receipt)==parent.base_geometry(reference),
            unchanged_world_points=array_pair_stats(self.cap.points[TARGET],points,self.np))
        diagnostics=dict(changed_raw_fields=[],changed_receipt_fields=[])
        if parent.base_geometry(receipt)!=parent.base_geometry(reference):
            if self.out is not None:
                diagnostics=mesh_pair_diagnostics(self.cap.clones[TARGET].data,mesh,self.np,self.out,"unchanged_copy",receipts=(reference,receipt))
                self.checkpoint("unchanged_copy_mismatch",baseline_diagnostics=diagnostics)
        admission=self.admit_copy(reference,receipt,mesh,diagnostics)
        self.checkpoint("copy_preconditions_recorded",copy_admission=admission,**{key:admission[key]
            for key in ("baseline_copy_bit_exact","copy_identity_qualified")})
        if not self.np.array_equal(points,self.cap.points[TARGET]):
            raise RuntimeError("Unchanged owned head world points differ from original snapshot")
        self._remove_mesh("probe_mesh")
        owned_sub=self.object.modifiers[index]
        owned_sub.show_viewport=False;owned_sub.show_render=False
        expected=source_settings.copy()
        expected[index]=dict(expected[index],settings=dict(expected[index]["settings"],show_viewport=False,show_render=False))
        if modifier_state(self.object)!=expected:raise RuntimeError("Owned LOD changed settings beyond one SIMPLE flag pair")
        mesh,points=self._evaluate("candidate")
        candidate_receipt=parent.mesh_receipt(mesh,self.np)
        self.checkpoint("candidate_read",candidate_geometry=candidate_receipt)
        counts=lambda row:(row["vertices"]["count"],row["triangles"]["count"])
        if (counts(reference)!=(36670,72728) or not 0<counts(candidate_receipt)[0]<36670
                or not 0<counts(candidate_receipt)[1]<72728):
            raise RuntimeError("Expected exact full head and a strictly smaller derived head")
        if (candidate_receipt["uv_layers"]!=reference["uv_layers"]
                or len(mesh.materials)!=len(self.cap.clones[TARGET].data.materials)):
            raise RuntimeError("LOD lost original UV layer bindings or material slots")
        self.assert_source()
        self.proof.update(source_before=self.before,source_stack=source_settings,owned_stack=expected,
            unchanged_copy_geometry_sha256=parent.digest(receipt),reference_geometry=reference,
            candidate_geometry=candidate_receipt,reference_vertices=36670,reference_triangles=72728,
            candidate_vertices=counts(candidate_receipt)[0],candidate_triangles=counts(candidate_receipt)[1],
            mutation="Only show_viewport/show_render=False on owned SIMPLE level1; no decimation, normal bake or source edits")
        self.checkpoint("candidate_qualified")
        self.points=points
        self.release_temporary()
        return mesh,self.proof

    def _remove_mesh(self,attribute):
        mesh=getattr(self,attribute)
        if mesh is None:return
        pointer=mesh.as_pointer()
        if (pointer in self.original_meshes or mesh.users!=0 or mesh.use_fake_user
                or any(getattr(o,"data",None)==mesh for o in self.bpy.data.objects)):
            raise RuntimeError("Unclassified/used owned head mesh; preserve ID: "+attribute)
        self.bpy.data.meshes.remove(mesh,do_unlink=False);setattr(self,attribute,None)

    def release_temporary(self):
        if self.object is not None:
            ob=self.object
            if (ob.as_pointer() in self.original_objects or ob.use_fake_user
                    or any(c!=self.cap.s.collection for c in ob.users_collection)):
                raise RuntimeError("Unclassified owned head object users; preserve ID")
            self.bpy.data.objects.remove(ob,do_unlink=True);self.object=None
        self._remove_mesh("base_mesh");self._remove_mesh("probe_mesh")
        self.assert_source()

    def take_candidate(self):
        if self.candidate is None:raise RuntimeError("No owned derived head to transfer")
        result=self.candidate;self.candidate=None
        return result

    def close(self):
        self.release_temporary();self._remove_mesh("candidate");self.assert_source()
        return dict(complete=True,source_unchanged=True,remaining_temporary_ids=0)


class ExperimentalHeadCopy(HeadCopy):
    """Deliberate LOD test, retaining the failed strict copy-identity verdict."""
    def __init__(self,cap,bpy,np,*,out=None,materials=None):
        materials=tuple(materials) if materials is not None else tuple(slot.material for slot in cap.sources[TARGET].material_slots)
        if not materials or any(material is None for material in materials):raise RuntimeError("Actual effective head materials required")
        records=[prove_head_uv_material(material) for material in materials]
        self.materials=materials
        self.shader_proof=dict(verified=True,generated_dependency=False,uv_map=HEAD_UV,materials=records)
        super().__init__(cap,bpy,np,out=out)
        self.checkpoint("experimental_shader_proven",shader_proof=self.shader_proof,effect_scope=EFFECT_SCOPE)

    def current_shader_proof(self):
        try:
            if [prove_head_uv_material(material) for material in self.materials]!=self.shader_proof["materials"]:
                raise RuntimeError("Effective head shader changed after proof")
            return self.shader_proof
        except BaseException as error:return dict(verified=False,error=repr(error))

    def admit_copy(self,reference,receipt,mesh,diagnostics):
        bindings=dict(reference=uv_bindings(self.cap.clones[TARGET].data),copied=uv_bindings(mesh))
        self.checkpoint("experimental_copy_preconditions",exact_uv_bindings=bindings)
        return experimental_copy_preconditions(reference,receipt,diagnostics,
            matrix_exact=self.proof.get("evaluation_matrix_equal") is True,
            world_points_exact=self.proof["unchanged_world_points"].get("byte_changes")==0,
            uv_binding_exact=bindings["reference"]==bindings["copied"],shader_proof=self.shader_proof)

    def build(self):
        mesh,proof=super().build()
        if uv_bindings(mesh)!=uv_bindings(self.cap.clones[TARGET].data):raise RuntimeError("Derived LOD changed exact native UV bindings")
        self.checkpoint("experimental_candidate_derived",candidate_uv_bindings=uv_bindings(mesh),effect_scope=EFFECT_SCOPE)
        return mesh,proof


def coordinate_attributes(cap,mesh,points,case):
    """Use the existing coordinate baker with candidate world points, no source mutation."""
    proxy=SimpleNamespace(material=cap.material,coordinate_by_copy=cap.coordinate_by_copy,
        coordinate_matrices=cap.coordinate_matrices,points={TARGET:points})
    type(cap)._coordinate_attributes(proxy,TARGET,mesh,case)


class HeadLODAdapter(parent.NativeVariantAdapter):
    def __init__(self,cap,bpy,np,out,stage):
        super().__init__(cap,bpy,np,out,stage)
        self.head=None;self.geometry_receipts={};self.non_targets=None
        self.prepared_states={};self.last_mesh_receipts={};self.mesh_observations=[];self.inspection_counts={}
        self.pending_payload=None;self.failure_evidence=None

    def prepare(self):
        from native_scale_probe import PixelScale
        from view_batch import plan_batches
        from eevee_batch_probe import stage_without_render
        from image_residency import ImageResidency
        cap,bpy,np=self.cap,self.bpy,self.np
        self.expected_view_layer=bpy.context.view_layer.as_pointer();self.assert_active_context()
        case=cap.base_cases[CASE]
        if (tuple(cap.render_keys)!=(CASE,) or case["role"]!="horse" or TARGET not in case["objects"]
                or case["groups"][TARGET]==case["role"] or len(case["slots"][TARGET])!=1
                or cap.s.frame_current_final!=96):
            raise RuntimeError("Exact phase96 horse_Bay camera-hidden one-slot head required")
        self.entries=[CASE+"__face_"+str(face) for face in FACES]
        for entry in self.entries:
            for name in sorted(case["objects"]):
                for material in case["slots"][name]:
                    if material:cap.tile_material(entry,material)
        effective=tuple(cap.tile_material(self.entries[0],material)[0] for material in case["slots"][TARGET])
        self.head=ExperimentalHeadCopy(cap,bpy,np,out=self.out,materials=effective)
        (self.out/"TARGET_PREFLIGHT.json").write_text(json.dumps(dict(target=TARGET,case=CASE,faces=FACES,
            original_source=self.head.before,gpu_render_attempts=0),indent=2,allow_nan=False),encoding="utf-8")
        self.original_mesh_ids={m.as_pointer() for m in bpy.data.meshes}
        _,derivation=self.head.build()
        self.mesh=self.head.take_candidate();self.mesh_owned=True
        identity=lambda:(bpy.data.filepath,tuple((scene.name,scene.as_pointer()) for scene in bpy.data.scenes))
        self.images=ImageResidency(lambda:bpy.data.images,lambda:cap.images.keys,lambda:cap.s,
            materials_getter=lambda:bpy.data.materials,main_identity=identity)
        before_images=self.images.begin_bookend()
        self.camera=PixelScale(cap);cap.restore_single();self.camera.set(2)
        self.boxes=cap._boxes(self.entries)
        plans=plan_batches(self.boxes,width=1024,max_pixels=2**20,max_entries=4)
        if len(plans)!=1 or len(plans[0].placements)!=4:raise RuntimeError("Exactly four unchanged native-film placements required")
        self.plan=plans[0];self.layout=cap._field_layout()
        group=[entry for entry,_,_ in self.plan.placements];cap._stage_pool(group)
        stage_without_render(cap,lambda:cap._render_arm(self.plan,self.boxes,"pbr2x",{e:i for i,e in enumerate(group)}),lambda:None)
        for index,entry in enumerate(group):
            ob=cap.tiles[index][TARGET]
            if ob.visible_camera is not False:raise RuntimeError("LOD target must remain camera-hidden in every pool slot")
            self.targets.append(dict(object=ob,data=ob.data,color=tuple(ob.color),entry=entry))
        reference_meshes={row["data"].as_pointer():row["data"] for row in self.targets}
        if len(reference_meshes)!=1:raise RuntimeError("One original horse-case head mesh required")
        reference=next(iter(reference_meshes.values()))
        colors=tuple(reference.materials)
        if len(self.mesh.materials)!=len(colors):raise RuntimeError("Candidate native material-slot count differs")
        indices=np.empty(len(self.mesh.polygons),np.int32);self.mesh.polygons.foreach_get("material_index",indices)
        for index,material in enumerate(colors):self.mesh.materials[index]=material
        after=np.empty_like(indices);self.mesh.polygons.foreach_get("material_index",after)
        if not np.array_equal(indices,after):raise RuntimeError("LOD effective material binding changed face indices")
        coordinate_attributes(cap,self.mesh,self.head.points,case)
        for role,mesh in (("reference",reference),("candidate",self.mesh)):
            state=capture_prepared_mesh(mesh,np,self.out,role)
            self.prepared_states[mesh.as_pointer()]=state
            self.geometry_receipts[mesh.as_pointer()]=state["receipt"]
            self.output_bytes+=(self.out/state["artifact"]["archive"]).stat().st_size+(self.out/state["artifact"]["file"]).stat().st_size
        self.non_targets=self.non_target_state()
        original_binding=self.binding_receipt();self.apply(True);self.inspect_active_meshes()
        candidate_binding=self.binding_receipt();self.restore()
        return dict(target=TARGET,case=CASE,faces=FACES,phase=96,original_pbr_scale=2,samples=64,
            baseline_copy_bit_exact=derivation["baseline_copy_bit_exact"],copy_identity_qualified=derivation["copy_identity_qualified"],
            effect_scope=EFFECT_SCOPE,
            derivation=derivation,image_bookend_before=before_images,
            plan=dict(width=self.plan.width,height=self.plan.height,placements=list(self.plan.placements)),boxes=self.boxes,
            reference_binding=original_binding,candidate_binding=candidate_binding,
            reference_pool_geometry=self.geometry_receipts[reference.as_pointer()],
            candidate_pool_geometry=self.geometry_receipts[self.mesh.as_pointer()],
            prepared_mesh_artifacts={role:state["artifact"]["file"] for role,mesh in (("reference",reference),("candidate",self.mesh))
                for state in (self.prepared_states[mesh.as_pointer()],)},mesh_metadata_observations=self.mesh_observations,
            primary_camera_meshes_unchanged=True,final_composition_performed=False,
            limits="Camera-hidden component experiment only; unchanged primary geometry does not prove unchanged secondary lighting")

    def non_target_state(self):
        targets={row["object"].as_pointer() for row in self.targets}
        return [(o.as_pointer(),o.data.as_pointer() if o.data else 0) for o in self.cap.s.objects if o.as_pointer() not in targets]

    def binding_receipt(self):
        rows=[];expected_objects={row["object"].as_pointer() for row in self.targets}
        for row in self.targets:
            ob=row["object"];mesh=ob.data
            owners={o.as_pointer() for o in self.bpy.data.objects if getattr(o,"data",None)==mesh}
            if (mesh not in (self.mesh,row["data"]) or mesh.users!=4 or owners!=expected_objects
                    or ob.as_pointer() not in self.cap._owned["objects"] or ob.visible_camera is not False
                    or ob.parent or ob.modifiers or ob.constraints or mesh.shape_keys or mesh.use_fake_user
                    or ob.instance_type!="NONE" or ob.is_modified(self.cap.s,"RENDER")
                    or tuple(ob.color)!=row["color"] or any(s.link!="DATA" for s in ob.material_slots)
                    or tuple(s.material for s in ob.material_slots)!=tuple(row["data"].materials)):
                raise RuntimeError("Owned camera-hidden head binding changed outside DATA-only LOD")
            rows.append(dict(entry=row["entry"],object=ob.as_pointer(),data=mesh.as_pointer(),users=mesh.users,
                visible_camera=False,vertices=len(mesh.vertices),triangles=len(mesh.loop_triangles),
                material_slots=[(s.link,s.material.as_pointer() if s.material else 0) for s in ob.material_slots]))
        return dict(rows=rows,distinct_data_ids=len({r["data"] for r in rows}),camera_hidden_only=True)

    def inspect_active_meshes(self):
        proof=self.head.current_shader_proof()
        meshes={row["object"].data.as_pointer():row["object"].data for row in self.targets}
        for pointer,mesh in meshes.items():
            state=self.prepared_states[pointer];current=parent.mesh_receipt(mesh,self.np)
            if (current==self.last_mesh_receipts.get(pointer) and uv_bindings(mesh)==state["uv_bindings"]
                    and proof==self.head.shader_proof):
                self.head.assert_source();continue
            count=self.inspection_counts.get(pointer,0)+1;self.inspection_counts[pointer]=count
            role="candidate" if mesh==self.mesh else "reference"
            observation=inspect_prepared_mesh(state,mesh,self.np,self.out,f"prepared_{role}_{count}",
                shader_proof=proof,source_guard=self.head.assert_source)
            self.mesh_observations.append(dict(role=role,**observation))
            self.last_mesh_receipts[pointer]=current  # Observation cache only; frozen prepared receipts/fields never change.

    def signature(self):
        try:
            self.head.assert_source()
            if self.non_target_state()!=self.non_targets:raise RuntimeError("Non-target/primary geometry DATA changed")
            self.inspect_active_meshes()
            return super().signature()
        except BaseException as error:
            if self.pending_payload is not None:
                try:self.failure_evidence=self.archive("signature_failed_attempt_"+str(self.render_attempts),self.pending_payload)
                except BaseException as archive_error:raise BaseExceptionGroup("Head signature and rendered evidence failed",[error,archive_error])
            raise

    def render(self):
        self.pending_payload=None
        payload,report=super().render();self.pending_payload=payload
        report.update(head_mesh_metadata_observations=list(self.mesh_observations),effect_scope=EFFECT_SCOPE,
            baseline_copy_bit_exact=self.head.proof["baseline_copy_bit_exact"])
        return payload,report

    def archive(self,label,payload):
        result=super().archive(label,payload)
        if payload is self.pending_payload:self.pending_payload=None
        return result

    def apply(self,candidate):
        if type(candidate) is not bool:raise ValueError("Explicit reference/LOD flag required")
        if not candidate:return self.restore()
        if self.head is not None:self.head.assert_source()
        for row in self.targets:row["object"].data=self.mesh
        self.bpy.context.view_layer.update()
        for row in self.targets:
            if row["object"].data!=self.mesh:raise RuntimeError("Actual pooled head DATA assignment failed")
        if self.non_targets is not None and self.non_target_state()!=self.non_targets:
            raise RuntimeError("LOD assignment changed non-target/primary DATA")

    def restore(self):
        failures=[]
        if self.head is not None:
            try:self.head.assert_source()
            except BaseException as error:failures.append(error)
        for row in self.targets:
            try:row["object"].data=row["data"]
            except BaseException as error:failures.append(error)
        try:self.bpy.context.view_layer.update()
        except BaseException as error:failures.append(error)
        for row in self.targets:
            try:
                if row["object"].data!=row["data"]:raise RuntimeError("Original pooled head DATA restoration failed")
            except BaseException as error:failures.append(error)
        if self.non_targets is not None:
            try:
                if self.non_target_state()!=self.non_targets:raise RuntimeError("Non-target DATA changed during restoration")
            except BaseException as error:failures.append(error)
        if failures:raise BaseExceptionGroup("Head LOD restoration failed",failures)

    def compare(self,current,reference):
        result=super().compare(current,reference)
        result["final_diagnostics"]=dict(scope="Archived CLY half/mm component layers only; no whole-actor final compositor or runtime proof",
            all_component_packets_equal=all(row["packet_byte_equal"] for row in result["contexts"].values()),
            quality_equivalence_verified=False,effect_scope=EFFECT_SCOPE,
            baseline_copy_bit_exact=self.head.proof["baseline_copy_bit_exact"])
        return result

    def close(self):
        if self.close_result is not None:return self.close_result
        failure=None;proof=None
        if self.head is not None:
            try:proof=self.head.close()
            except BaseException as error:failure=repr(error)
        result=super().close()
        if failure is not None:
            result["complete"]=False;result["errors"].append("owned_source_evaluation: "+failure)
        elif proof is not None:result["steps"]["owned_source_evaluation"]=proof
        if self.head is not None:
            try:self.head.assert_source();result["steps"]["original_head_after_pool_close"]=dict(unchanged=True)
            except BaseException as error:
                result["complete"]=False;result["errors"].append("original_head_after_pool_close: "+repr(error))
        result["steps"]["prepared_mesh_observations"]=list(self.mesh_observations)
        if self.failure_evidence is not None:result["steps"]["signature_failure_rendered_fields"]=self.failure_evidence
        self.prepared_states.clear();self.pending_payload=None
        return result


def file_sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as stream:
        while block:=stream.read(2**20):h.update(block)
    return h.hexdigest()


def probe_candidate_binding(head,bpy,np,out,stages):
    """Use the same prepared inspector after only owned binding/view-layer update."""
    mesh=head.candidate
    if mesh is None or mesh.users!=0:raise RuntimeError("Cheap binding probe requires an unused owned candidate")
    state=capture_prepared_mesh(mesh,np,out,"candidate")
    protected={ob.as_pointer() for ob in bpy.data.objects};obj=None
    result=dict(complete=False,errors=[],cleanup={},prepared_artifact=state["artifact"]["file"],
        operations="Owned object creation/link/DATA binding and view_layer.update only; no bounds read, Mesh.update or rendering")
    try:
        obj=bpy.data.objects.new("CAT_Head_LOD_Binding_Probe",mesh)
        if obj.as_pointer() in protected:raise RuntimeError("Binding probe object aliases protected Main ID")
        obj.hide_render=True;obj.hide_viewport=False
        head.cap.s.collection.objects.link(obj);obj.hide_set(False)
        obj.matrix_world=head.cap.clones[TARGET].matrix_world.copy()
        stages("before_owned_candidate_binding_update")
        bpy.context.view_layer.update()
        result["observation"]=inspect_prepared_mesh(state,mesh,np,out,"prepared_candidate_1",
            shader_proof=head.current_shader_proof(),source_guard=head.assert_source)
        stages("after_owned_candidate_binding_update",metadata_advisory=result["observation"]["metadata_advisory"])
        result["complete"]=True
    except BaseException as error:result["errors"].append(repr(error))
    finally:
        try:
            if obj is not None:
                if (obj.as_pointer() in protected or obj.use_fake_user
                        or any(collection!=head.cap.s.collection for collection in obj.users_collection)):
                    raise RuntimeError("Unclassified binding-probe object users; preserve ID")
                bpy.data.objects.remove(obj,do_unlink=True)
            if mesh.users!=0:raise RuntimeError("Candidate retains users after binding-probe cleanup")
            head.assert_source();result["cleanup"]=dict(complete=True,remaining_probe_objects=0,candidate_users=mesh.users,source_exact=True)
        except BaseException as error:
            result["complete"]=False;result["cleanup"]=dict(complete=False,error=repr(error))
    return result


def run_copy_fixture(target,bpy,np,out,stages,*,appended_ids):
    """One owned Scene and the real staged snapshot/HeadCopy; never a Capture."""
    result=dict(complete=False,errors=[],cleanup={},phase=96,render_attempts=0,
        scope="Appended saved-source frame96 only; no production Session.select/update or full assembly authority")
    head=scene=None
    try:
        objects=[ob for ob in appended_ids if isinstance(ob,bpy.types.Object)]
        if target not in objects or not 1<=len(objects)<=16 or any(ob.users_collection for ob in objects):
            raise RuntimeError("One bounded unlinked appended object/rig closure required")
        scene=bpy.data.scenes.new("CAT_Head_Copy_Fixture")
        for ob in objects:scene.collection.objects.link(ob);ob.hide_render=True;ob.hide_viewport=False
        with bpy.context.temp_override(scene=scene,view_layer=scene.view_layers[0]):
            import snapshot as staged
            cap=SimpleNamespace(s=scene,sources={TARGET:target},clones={},tiles={},tile_geometry={},cases={},
                coordinates={},maximum=0.,session=SimpleNamespace(update=lambda frame:scene.frame_set(frame)),
                world_geometry=staged._world_geometry)
            stages("before_one_head_staged_snapshot",appended_objects=len(objects))
            staged.StagedNativeCapture.snapshot(cap,96)
            stages("after_one_head_staged_snapshot",vertices=len(cap.clones[TARGET].data.vertices),triangles=len(cap.triangles[TARGET]))
            head=ExperimentalHeadCopy(cap,bpy,np,out=out)
            _,proof=head.build()
            result["binding_probe"]=probe_candidate_binding(head,bpy,np,out,stages)
            if result["binding_probe"]["complete"] is not True:raise RuntimeError("Cheap candidate binding inspection failed")
            result.update(complete=True,derivation=proof,baseline_method="StagedNativeCapture.snapshot",
                baseline_copy_bit_exact=proof["baseline_copy_bit_exact"],copy_identity_qualified=proof["copy_identity_qualified"],
                effect_scope=EFFECT_SCOPE,
                candidate_vertices=proof["candidate_vertices"],candidate_triangles=proof["candidate_triangles"])
    except BaseException as error:
        result["errors"].append(repr(error))
        if head is not None:result["derivation"]=head.proof
    finally:
        if head is not None:
            try:
                with bpy.context.temp_override(scene=scene,view_layer=scene.view_layers[0]):result["cleanup"]=head.close()
            except BaseException as error:
                result["complete"]=False;result["cleanup"]=dict(complete=False,error=repr(error))
    return result


def fixture_source_paths(paths):
    """Exclude only two unexecuted pool modules; refuse any actual import."""
    unused={(HERE/name).resolve() for name in ("hybrid_batch.py","render_catalog.py")}
    for module in list(sys.modules.values()):
        filename=getattr(module,"__file__",None)
        if isinstance(filename,str) and Path(filename).name in ("hybrid_batch.py","render_catalog.py"):
            if Path(filename).resolve() in unused:raise RuntimeError("Source-only fixture forbids loaded "+Path(filename).name)
    return [Path(path) for path in paths if Path(path).resolve() not in unused]


def uv_factory_main_state(bpy):
    """Full factory ID/user/incoming-edge receipt for the UV-only diagnostic."""
    incoming=bpy.data.user_map()
    if len(incoming)>4096:raise RuntimeError("UV factory Main proof exceeds4096IDs")
    return {item.as_pointer():dict(name=item.name,python_type=type(item).__name__,users=item.users,
        fake=bool(item.use_fake_user),extra=bool(getattr(item,"use_extra_user",False)),
        session_uid=getattr(item,"session_uid",None),
        incoming=sorted((type(user).__name__,user.as_pointer()) for user in users))
        for item,users in incoming.items()}


def uv_factory_scene_state(bpy):
    """Protect the caller's scene/context while the owned scene advances."""
    return dict(context_scene=bpy.context.scene.as_pointer(),context_layer=bpy.context.view_layer.as_pointer(),
        scenes=[dict(pointer=scene.as_pointer(),name=scene.name,frame=scene.frame_current,
            subframe=scene.frame_subframe,frame_start=scene.frame_start,frame_end=scene.frame_end,
            camera=scene.camera.as_pointer() if scene.camera else 0,world=scene.world.as_pointer() if scene.world else 0,
            use_nodes=scene.use_nodes,engine=scene.render.engine,
            resolution=[scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage])
            for scene in bpy.data.scenes])


def source_stack_probe(args,*,evaluate=False,uv_repeat=False,uv_race=False):
    """Append only the saved head and inspect eligibility, without a Capture/render."""
    if sum((bool(evaluate),bool(uv_repeat),bool(uv_race)))>1:raise ValueError("One finite append-only diagnostic required")
    from hybrid_batch_probe import validate_paths,pin_sources,source_paths,current_memory_sampler,StageLog
    from material_probe import await_start
    out,_,_=validate_paths(args.out,args.scratch,args.cache)
    paths=fixture_source_paths(source_paths())+[Path(__file__),HERE/"variant_field_probe.py"]
    if uv_repeat or uv_race:paths.append(HERE/"source_uv_repeat.py")
    pins=pin_sources(args.source_ref,paths=paths)
    await_start(args.start_token)
    budget=json.loads(args.start_token.read_text(encoding="utf-8"))["jobCommitLimitBytes"]
    if type(budget) is not int or not 0<budget<=2*2**30:
        raise RuntimeError("Append-only head eligibility fixture requires at most2GiB whole-Job commit")
    sample,startup=current_memory_sampler()
    actual_budget=sample()["job_limit_bytes"]
    if type(actual_budget) is not int or actual_budget!=budget:
        raise RuntimeError("Actual eligibility Job cap differs from START")
    frozen=parent.ROOT/"art/cataphract/production/full_variants_20261028/inputs.json"
    item=next(row for row in json.loads(frozen.read_text(encoding="utf-8"))["actions"] if row["action"]=="lance_walk")
    source=parent.ROOT/item["scene"]
    if file_sha(source)!=item["sha256"]:raise RuntimeError("Frozen lance_walk scene SHA differs before append")
    out.mkdir(parents=True,exist_ok=True);stages=StageLog(out/"stages.jsonl",sample)
    result=dict(schema="cat-head-source-uv-race/1" if uv_race else "cat-head-source-uv-repeat/1" if uv_repeat else "cat-head-copy-baseline/1" if evaluate else "cat-head-saved-stack-eligibility/1",complete=False,eligible=False,
        source_ref=args.source_ref,source_files=pins,scene=item["scene"],scene_sha256=item["sha256"],
        unused_sources_excluded=["hybrid_batch.py","render_catalog.py"],
        target=TARGET,hard_job_limit_bytes=budget,memory_startup=startup,render_attempts=0,
        original_assets_written=False,promoted=False,quality_equivalence_verified=False,errors=[],cleanup={})
    bpy=None;before=None;owned=[];factory_main=factory_scene=None
    try:
        import bpy
        if uv_race:
            from source_uv_repeat import race_native_contract
            result["native_contract"]=race_native_contract(bpy)
        before={ob.as_pointer():ob for ob in bpy.data.user_map()}
        if uv_repeat or uv_race:
            factory_main=uv_factory_main_state(bpy);factory_scene=uv_factory_scene_state(bpy)
        stages("before_head_append")
        with bpy.data.libraries.load(str(source),link=False) as (available,requested):
            if TARGET not in available.objects:raise RuntimeError("Saved scene has no exact head object")
            requested.objects=[TARGET]
        target=requested.objects[0]
        owned=[ob for ob in bpy.data.user_map() if ob.as_pointer() not in before]
        stages("after_head_append",appended_ids=len(owned))
        if (target is None or target.as_pointer() in before or target.type!="MESH"
                or target.users_collection):raise RuntimeError("Expected one unlinked appended source head")
        target.data.calc_loop_triangles()
        result["actual_saved_stack"]=modifier_state(target,identities=True)
        result["raw_saved_mesh"]=dict(vertices=len(target.data.vertices),triangles=len(target.data.loop_triangles),
            shape_keys=target.data.shape_keys is not None,uv_layers=[uv.name for uv in target.data.uv_layers],
            material_slots=[slot.material.name if slot.material else None for slot in target.material_slots])
        try:
            result["simple_modifier_index"]=eligible_simple(target);result["eligible"]=True
        except Exception as error:result["eligibility_error"]=repr(error)
        result["complete"]=True
        if evaluate:
            result["evaluation_requested"]=True
            if not result["eligible"]:raise RuntimeError("Saved head is ineligible; no alternative copy experiment")
            import numpy as np
            result["copy_probe"]=run_copy_fixture(target,bpy,np,out,stages,appended_ids=tuple(owned))
            result.update(baseline_copy_bit_exact=result["copy_probe"].get("baseline_copy_bit_exact"),
                copy_identity_qualified=result["copy_probe"].get("copy_identity_qualified",False),effect_scope=EFFECT_SCOPE)
            if result["copy_probe"]["complete"] is not True:raise RuntimeError("One-head unchanged-copy baseline remains unqualified")
        if uv_repeat:
            if not result["eligible"]:raise RuntimeError("Saved head is ineligible; no UV alternative stack")
            import numpy as np
            from source_uv_repeat import run_fixture
            result["uv_repeat_probe"]=run_fixture(target,bpy,np,out,stages,appended_ids=tuple(owned),
                modifier_reader=modifier_state,pair_stats=array_pair_stats)
            if result["uv_repeat_probe"].get("complete") is not True:
                raise RuntimeError("One-head source UV observation incomplete")
        if uv_race:
            if not result["eligible"]:raise RuntimeError("Saved head is ineligible; no UV alternative stack")
            import numpy as np
            from source_uv_repeat import run_race_fixture
            result["uv_race_probe"]=run_race_fixture(target,bpy,np,out,stages,appended_ids=tuple(owned),
                modifier_reader=modifier_state,pair_stats=array_pair_stats)
            if result["uv_race_probe"].get("complete") is not True:
                raise RuntimeError("One-head direct UV race observation incomplete")
    except BaseException as error:result["complete"]=False;result["errors"].append(repr(error))
    finally:
        if bpy is not None and before is not None:
            try:
                users=bpy.data.user_map()
                owned=[ob for ob in users if ob.as_pointer() not in before]
                owned_ids={ob.as_pointer() for ob in owned}
                if any(user.as_pointer() not in owned_ids for ob in owned for user in users[ob]):
                    raise RuntimeError("Appended ID has a protected/external user; preserve closure")
                bpy.data.batch_remove(ids=tuple(owned))
                after={ob.as_pointer() for ob in bpy.data.user_map()}
                if after!=set(before):raise RuntimeError("Original Main ID inventory differs after appended closure cleanup")
                result["cleanup"]=dict(complete=True,removed_appended_ids=len(owned),original_ids_preserved=True)
                if (uv_repeat or uv_race) and factory_main is not None:
                    current={ob.as_pointer():ob for ob in bpy.data.user_map()}
                    if any(current.get(key) is not item for key,item in before.items()):
                        raise RuntimeError("UV factory original ID wrappers changed")
                    if uv_factory_main_state(bpy)!=factory_main:
                        raise RuntimeError("UV factory original users/incoming references changed")
                    if uv_factory_scene_state(bpy)!=factory_scene:
                        raise RuntimeError("UV factory original scene/context changed")
                    result["cleanup"].update(original_ids_users_and_incoming_refs_exact=True,
                        original_scene_and_context_exact=True)
            except BaseException as error:
                result["complete"]=False;result["cleanup"]=dict(complete=False,error=repr(error))
        try:
            if file_sha(source)!=item["sha256"]:raise RuntimeError("Frozen source scene changed")
            loaded=[Path(module.__file__) for module in list(sys.modules.values())
                if isinstance(getattr(module,"__file__",None),str) and Path(module.__file__).is_relative_to(parent.ROOT)
                and Path(module.__file__).suffix==".py"]
            pins.update(pin_sources(args.source_ref,paths=fixture_source_paths(loaded)))
            if pin_sources(args.source_ref,paths=[parent.ROOT/p for p in pins])!=pins:
                raise RuntimeError("Eligibility sources changed")
        except BaseException as error:result["complete"]=False;result["errors"].append(repr(error))
        stages("head_eligibility_complete",complete=result["complete"],eligible=result["eligible"])
        stages.close();result["stage_memory"]=stages.summary()
        path=out/("SOURCE_UV_RACE.json" if uv_race else "SOURCE_UV_REPEAT.json" if uv_repeat else "SOURCE_STACK.json");pending=path.with_suffix(".pending")
        payload=json.dumps(result,indent=2,allow_nan=False)+"\n"
        if uv_race:
            from source_uv_repeat import MAX_RACE_OUTPUT_BYTES,MAX_RACE_RECEIPT_BYTES
            size=len(payload.encode("utf-8"))
            if size>MAX_RACE_RECEIPT_BYTES or size+sum(p.stat().st_size for p in out.iterdir() if p.is_file())>MAX_RACE_OUTPUT_BYTES:
                raise RuntimeError("UV race receipt/total numeric output exceeds bounded recipe")
        pending.write_text(payload,encoding="utf-8");pending.replace(path)
    if not result["complete"]:raise RuntimeError("Saved head eligibility fixture incomplete; inspect "+path.name)
    print(json.dumps(dict(source_stack=str(path),complete=True,eligible=result["eligible"],render_attempts=0)))
    return result


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out","scratch","cache"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    fixture=parser.add_mutually_exclusive_group()
    fixture.add_argument("--source-stack-only",action="store_true")
    fixture.add_argument("--source-copy-only",action="store_true")
    fixture.add_argument("--source-uv-repeat-only",action="store_true")
    fixture.add_argument("--uv-race-diagnostic",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.source_stack_only:return source_stack_probe(args)
    if args.source_copy_only:return source_stack_probe(args,evaluate=True)
    if args.source_uv_repeat_only:return source_stack_probe(args,uv_repeat=True)
    if args.uv_race_diagnostic:return source_stack_probe(args,uv_race=True)
    return parent.run_probe(args,cases=(CASE,),faces=FACES,target=TARGET,adapter_factory=HeadLODAdapter,
        extra_sources=(Path(__file__),),experiment="derived-head-lod")


if __name__=="__main__":main()
