"""Finite actual shield material inventory; no shader transfer or native draw.

Import only stdlib until the owned4GiB worker token and committed inputs pass.
Unknown RNA subtrees remain explicit evidence gaps, never positive classification.
"""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MAX_JSON_BYTES=16*1024**2
MAX_NODES=1000
MAX_MATERIALS=2048
MAX_IMAGES=2048
MAX_ITEMS=256
MAX_ELEMENTS=2_000_000
MAX_TOTAL_NODES=20_000
MAX_RECORD_BYTES=14*1024**2
MAX_EXPANDED_BYTES=128*1024**2


class InventoryLimit(ValueError):pass


def encoded_size(value):
    return sum(len(chunk.encode("utf-8")) for chunk in
        json.JSONEncoder(ensure_ascii=True,allow_nan=False,separators=(",",":")).iterencode(value))


class MetadataPool:
    """Exact typed JSON values; references occur only in schema-owned fields.

    JSON keys preserve metadata record identity separately from Material/Image
    identity. Canonical bytes distinguish bool/int, int/float and signed zero;
    no graph digest or Python equality is used to merge physical closures.
    """
    def __init__(self,account):self.rows,self.keys,self.account={},{},account
    def intern(self,kind,value):
        canonical=json.dumps([kind,value],ensure_ascii=True,allow_nan=False,
                             separators=(",",":"),sort_keys=True).encode("utf-8")
        if canonical in self.keys:return self.keys[canonical]
        key="d"+str(len(self.rows));row=dict(kind=kind,value=value)
        self.account(row,"metadata:"+kind,key)
        self.rows[key],self.keys[canonical]=row,key
        return key
    def resolve(self,key,kind):
        row=self.rows[key]
        if row["kind"]!=kind:raise ValueError("Wrong typed metadata reference")
        return row["value"]


def compact_material(record,pool):
    """Retain every field, replacing only explicit metadata fields with IDs."""
    def typed(row,name,kind="rna"):
        row[name+"_ref"]=pool.intern(kind,row.pop(name))
    def color_ramp(row):typed(row,"rna");return row
    for name in ("rna","node_tree_rna","cycles"):typed(record,name)
    for node in record["nodes"]:
        typed(node,"rna")
        for direction in ("inputs","outputs"):
            refs=[]
            for socket in node.pop(direction):
                typed(socket,"rna");refs.append(pool.intern("socket",socket))
            node[direction+"_refs"]=refs
        if "image_user" in node:typed(node,"image_user")
        if "color_ramp" in node:node["color_ramp"]=color_ramp(node["color_ramp"])
        for name in ("texture_mapping","color_mapping"):
            if name in node:
                mapping=node.pop(name)
                if "color_ramp" in mapping:
                    node[name+"_color_ramp"]=color_ramp(mapping.pop("color_ramp"))
                node[name+"_ref"]=pool.intern("rna",mapping)
    description=record.pop("legacy_readable_description")
    for node in description.get("nodes",[]):
        node["inputs_refs"]=[pool.intern("legacy_socket",v) for v in node.pop("inputs",[])]
        if "image" in node:typed(node,"image","legacy_image")
    record["legacy_readable_description_ref"]=pool.intern("legacy_description",description)
    return record


def expand_material(record,metadata):
    """Offline schema-specific reader; arbitrary custom dictionaries stay raw."""
    # Copies give the caller owned values. Expansion is finite and separately
    # capped; only schema-owned fields trigger references, never source custom data.
    import copy
    total=0
    def get(key,kind):
        nonlocal total
        row=metadata[key]
        if row["kind"]!=kind:raise ValueError("Wrong typed metadata reference")
        total+=encoded_size(row["value"])
        if total>MAX_EXPANDED_BYTES:raise InventoryLimit("Metadata expansion exceeded")
        return copy.deepcopy(row["value"])
    def typed(row,name,kind="rna"):row[name]=get(row.pop(name+"_ref"),kind)
    def color_ramp(row):typed(row,"rna");return row
    result=copy.deepcopy(record)
    for name in ("rna","node_tree_rna","cycles"):typed(result,name)
    for node in result["nodes"]:
        typed(node,"rna")
        for direction in ("inputs","outputs"):
            node[direction]=[get(key,"socket") for key in node.pop(direction+"_refs")]
            for socket in node[direction]:typed(socket,"rna")
        if "image_user_ref" in node:typed(node,"image_user")
        if "color_ramp" in node:node["color_ramp"]=color_ramp(node["color_ramp"])
        for name in ("texture_mapping","color_mapping"):
            if name+"_ref" in node:
                typed(node,name)
                if name+"_color_ramp" in node:
                    node[name]["color_ramp"]=color_ramp(node.pop(name+"_color_ramp"))
    typed(result,"legacy_readable_description","legacy_description")
    for node in result["legacy_readable_description"].get("nodes",[]):
        node["inputs"]=[get(key,"legacy_socket") for key in node.pop("inputs_refs")]
        if "image_ref" in node:typed(node,"image","legacy_image")
    return result


def expand_image(record,metadata):
    import copy
    result=copy.deepcopy(record)
    for name in ("rna","colorspace_rna"):
        row=metadata[result.pop(name+"_ref")]
        if row["kind"]!="rna":raise ValueError("Wrong typed image metadata reference")
        if encoded_size(row["value"])>MAX_EXPANDED_BYTES:raise InventoryLimit("Image metadata expansion exceeded")
        result[name]=copy.deepcopy(row["value"])
    return result


def plain(value,depth=0):
    if depth>4:raise InventoryLimit("RNA value nesting exceeded")
    if value is None or type(value) in (bool,int):return value
    if isinstance(value,str):
        if len(value)>4096:raise InventoryLimit("RNA string exceeded bound")
        return value
    if isinstance(value,float):
        if not math.isfinite(value):return {"nonfinite":repr(value)}
        return value
    if hasattr(value,"items"):
        if len(value)>MAX_ITEMS:raise InventoryLimit("RNA mapping exceeded bound")
        return {str(k):plain(v,depth+1) for k,v in value.items()}
    try:
        if len(value)>MAX_ITEMS:raise InventoryLimit("RNA array exceeded bound")
        return [plain(v,depth+1) for v in value]
    except TypeError:return {"unsupported_value_type":type(value).__name__}


def ref(value):
    if value is None:return None
    return dict(type=type(value).__name__,name=getattr(value,"name",None),
                pointer=int(value.as_pointer()) if hasattr(value,"as_pointer") else None)


def properties(owner,handled=()):
    """Read every scalar RNA property; classify every remaining property."""
    result={"scalars":{},"references":{},"unreadable":{}}
    if owner is None:return result
    props=owner.bl_rna.properties
    if len(props)>512:raise InventoryLimit("RNA property population exceeded")
    for prop in props:
        name=prop.identifier
        if name=="rna_type" or name in handled:continue
        try:
            value=getattr(owner,name)
            if prop.type in ("BOOLEAN","INT","FLOAT","STRING","ENUM"):
                result["scalars"][name]=plain(value)
            elif value is None:result["references"][name]=None
            else:
                result["references"][name]=dict(rna_type=prop.type,
                    count=len(value) if prop.type=="COLLECTION" else None,
                    target=ref(value) if prop.type=="POINTER" else None,
                    classification="unsupported_or_identity_only")
        except InventoryLimit:raise
        except Exception as error:result["unreadable"][name]=type(error).__name__
    return result


def custom_properties(owner):
    keys=list(owner.keys()) if hasattr(owner,"keys") else []
    if len(keys)>MAX_ITEMS:raise InventoryLimit("Custom property population exceeded")
    return {str(key):plain(owner[key]) for key in keys if key!="_RNA_UI"}


def sockets(values):
    if len(values)>MAX_ITEMS:raise InventoryLimit("Node socket population exceeded")
    return [dict(index=i,name=s.name,identifier=s.identifier,
        socket_type=getattr(s,"bl_socket_idname",getattr(s,"type",None)),
        default=plain(s.default_value) if hasattr(s,"default_value") else None,
        rna=properties(s,handled=("node","default_value","links"))) for i,s in enumerate(values)]


def ramp(value):
    if value is None:return None
    if len(value.elements)>MAX_ITEMS:raise InventoryLimit("Color ramp element population exceeded")
    return dict(rna=properties(value,handled=("elements",)),
        elements=[dict(position=float(e.position),color=plain(e.color)) for e in value.elements])


def array_digest(data,attribute,code,columns):
    if len(data)>MAX_ELEMENTS:raise InventoryLimit("Mesh metadata array exceeded")
    if sys.byteorder!="little" or array(code).itemsize!=4:
        raise InventoryLimit("Mesh metadata requires native little-endian32-bit storage")
    values=array(code,[0])*(len(data)*columns)
    data.foreach_get(attribute,values)
    return dict(count=len(data),columns=columns,storage=code,
                sha256=hashlib.sha256(memoryview(values)).hexdigest())


def mesh_description(obj):
    if obj.type!="MESH":
        return dict(scope="Raw source constructor object",type=obj.type,
                    classification="unsupported_nonmesh_geometry")
    mesh=obj.data
    if len(mesh.vertices)>MAX_ELEMENTS or len(mesh.polygons)>MAX_ELEMENTS or len(mesh.uv_layers)>16:
        raise InventoryLimit("Shield mesh metadata exceeded")
    counts={}
    for polygon in mesh.polygons:
        key=str(int(polygon.material_index));counts[key]=counts.get(key,0)+1
    layers=[dict(name=layer.name,active_render=bool(layer.active_render),
        active_clone=bool(layer.active_clone),uv=array_digest(layer.data,"uv","f",2)) for layer in mesh.uv_layers]
    attrs=[]
    if len(mesh.attributes)>128:raise InventoryLimit("Mesh attribute population exceeded")
    for attr in mesh.attributes:
        row=dict(name=attr.name,type=attr.data_type,domain=attr.domain,count=len(attr.data))
        layout={"FLOAT":("value","f",1),"INT":("value","i",1),
                "FLOAT_VECTOR":("vector","f",3),"FLOAT_COLOR":("color","f",4),
                "BYTE_COLOR":("color","f",4)}.get(attr.data_type)
        if layout:row["values"]=array_digest(attr.data,*layout)
        else:row["classification"]="unsupported_attribute_storage"
        attrs.append(row)
    return dict(scope="Raw source mesh at constructor frame; not evaluated snapshot/normal equality",
        vertices=len(mesh.vertices),polygons=len(mesh.polygons),face_material_counts=counts,
        uv_active_index=int(mesh.uv_layers.active_index),uv_layers=layers,attributes=attrs,
        modifiers=[dict(name=m.name,type=m.type,show_render=bool(m.show_render)) for m in obj.modifiers])


def case_selection(capture,expected):
    selected={key:case for key,case in capture.cases.items() if key.startswith("shield_")}
    if set(selected)!=set(expected) or len(selected)!=60:
        raise InventoryLimit("Actual shield cases must cover the exact frozen60 appearances")
    return selected


class MaterialInventory:
    def __init__(self,native,description,hash_scope,releaser):
        self.native,self.description,self.hash_scope,self.releaser=native,description,hash_scope,releaser
        self.images,self.materials,self.appearances={},{},{}
        self.image_objects,self.material_objects={},{}
        self.total_nodes,self.record_bytes,self.expanded_bytes=0,0,0
        self.categories,self.largest={},[]
        self.current={};self.last_record=None
        self.metadata=MetadataPool(self.account)

    def account(self,row,category="unclassified",identity=None):
        # Count encoded bytes without another full string or waiting until all
        # live records have accumulated. Final streaming publication has its
        # own16MiB gate;2MiB remains for cases/UV digests/source guards.
        count=encoded_size(row)
        record=dict(category=category,identity=identity,bytes=count)
        self.last_record=record
        self.largest=sorted(self.largest+[record],key=lambda v:v["bytes"],reverse=True)[:8]
        group=self.categories.setdefault(category,dict(attempts=0,bytes=0))
        group["attempts"]+=1;group["bytes"]+=count
        if self.record_bytes+count>MAX_RECORD_BYTES:
            raise InventoryLimit("Aggregate inventory metadata byte budget exceeded")
        self.record_bytes+=count

    def account_expansion(self,row):
        self.expanded_bytes+=encoded_size(row)
        if self.expanded_bytes>MAX_EXPANDED_BYTES:
            raise InventoryLimit("Aggregate logical metadata expansion exceeded")

    def progress(self):
        return dict(current=self.current,material_identities=len(self.materials),image_identities=len(self.images),
            appearances=len(self.appearances),metadata_definitions=len(self.metadata.rows),total_nodes=self.total_nodes,
            accepted_record_bytes=self.record_bytes,logical_expanded_bytes=self.expanded_bytes,
            last_record=self.last_record,categories=self.categories,largest_records=self.largest)

    def image(self,image):
        pointer=int(image.as_pointer());key="i"+str(pointer)
        if key in self.images:
            if image!=self.image_objects[key]:raise RuntimeError("Image identity recycled")
            return key
        if len(self.images)>=MAX_IMAGES:raise InventoryLimit("Image identity population exceeded")
        row=dict(identity=ref(image),source=image.source,type=image.type,colorspace=image.colorspace_settings.name,
            alpha_mode=image.alpha_mode,is_dirty=bool(image.is_dirty),packed=[],unsupported=[])
        packed=list(image.packed_files)
        if len(packed)>64:raise InventoryLimit("Packed-file population exceeded")
        try:
            for item in packed:
                file=item.packed_file
                if not 0<file.size<=64*1024**2:raise InventoryLimit("Packed image byte bound exceeded")
                row["packed"].append(dict(bytes=int(file.size),sha256=hashlib.sha256(file.data).hexdigest(),
                    filepath=getattr(item,"filepath",None),view=getattr(item,"view",None),
                    tile_number=getattr(item,"tile_number",None)))
            if image.source=="FILE" and packed:
                row.update(size=list(image.size),channels=int(image.channels),is_float=bool(image.is_float))
                row["file_format"]=image.file_format
            else:row["unsupported"].append("Nonpacked/static-file decoded metadata not requested")
            # Image.file_format and other scalar RNA getters can acquire ibuf.
            # Read these before the final release, never immediately after it.
            row["rna"]=properties(image,handled=("size","channels","is_float","pixels","depth","resolution",
                "frame_duration","bindcode","has_data","packed_file","packed_files","tiles","colorspace_settings","file_format"))
            tiles=image.tiles if hasattr(image,"tiles") else ()
            if len(tiles)>64:raise InventoryLimit("Image tile population exceeded")
            row["tiles"]=[dict(number=getattr(tile,"number",None),label=getattr(tile,"label",None)) for tile in tiles]
            row["colorspace"]=image.colorspace_settings.name
            row["colorspace_rna"]=properties(image.colorspace_settings)
        finally:self.releaser.release(image)
        self.account_expansion(row)
        for name in ("rna","colorspace_rna"):
            row[name+"_ref"]=self.metadata.intern("rna",row.pop(name))
        self.account(row,"image",key)
        self.images[key],self.image_objects[key]=row,image
        return key

    def _legacy(self,material):
        """Reuse the original readable description with already observed sizes.

        Only image.size is a plain cached metadata view; the complete actual
        RNA inventory below remains the classification evidence. No live image
        buffer is kept alive by the legacy helper's sequential size reads.
        """
        inventory=self
        class ImageView:
            def __init__(self,image):self.image=image
            def __getattr__(self,name):
                if name=="size":return inventory.images[inventory.image(self.image)].get("size",[0,0])
                return getattr(self.image,name)
        class NodeView:
            def __init__(self,node):self.node=node
            def __getattr__(self,name):
                value=getattr(self.node,name)
                return ImageView(value) if name=="image" and value is not None else value
        class MaterialView:
            def __getattr__(self,name):
                if name=="node_tree" and material.node_tree:
                    return SimpleNamespace(nodes=[NodeView(n) for n in material.node_tree.nodes],links=material.node_tree.links)
                return getattr(material,name)
        return self.description(MaterialView())

    def material(self,material):
        pointer=int(material.as_pointer());key="m"+str(pointer)
        if key in self.materials:
            if material!=self.material_objects[key]:raise RuntimeError("Material identity recycled")
            return key
        if len(self.materials)>=MAX_MATERIALS:raise InventoryLimit("Material identity population exceeded")
        tree=material.node_tree
        if tree and (len(tree.nodes)>MAX_NODES or len(tree.links)>8192):
            raise InventoryLimit("Node/link population exceeded")
        self.total_nodes+=len(tree.nodes) if tree else 0
        if self.total_nodes>MAX_TOTAL_NODES:raise InventoryLimit("Aggregate node population exceeded")
        try:
            with self.hash_scope() as scope:native_graph=self.native.graph(material)
            nodes=[]
            for node in tree.nodes if tree else ():
                row=dict(name=node.name,bl_idname=node.bl_idname,type=node.type,
                    rna=properties(node,handled=("inputs","outputs","internal_links","image","image_user",
                        "object","color_ramp","texture_mapping","color_mapping","parent")),
                    inputs=sockets(node.inputs),outputs=sockets(node.outputs),custom=custom_properties(node),
                    parent=ref(getattr(node,"parent",None)),
                    unsupported_subtree=node.type in ("GROUP","SCRIPT"))
                if hasattr(node,"image") and node.image:row["image"]=self.image(node.image)
                if hasattr(node,"image_user"):row["image_user"]=properties(node.image_user)
                if hasattr(node,"object"):
                    obj=node.object;row["coordinate_object"]=ref(obj)
                    if obj is not None:row["coordinate_matrix_world"]=plain(obj.matrix_world)
                if hasattr(node,"color_ramp"):row["color_ramp"]=ramp(node.color_ramp)
                for name in ("texture_mapping","color_mapping"):
                    if hasattr(node,name):
                        value=getattr(node,name);row[name]=properties(value,handled=("color_ramp",))
                        if hasattr(value,"color_ramp"):row[name]["color_ramp"]=ramp(value.color_ramp)
                row["internal_links"]=[dict(source=l.from_socket.identifier,target=l.to_socket.identifier)
                                         for l in node.internal_links]
                nodes.append(row)
            result=dict(identity=ref(material),use_nodes=bool(material.use_nodes),native_graph_sha256=native_graph,
                native_hash_scope=scope.report(),rna=properties(material,handled=("node_tree","cycles")),
                node_tree_rna=properties(tree,handled=("nodes","links")),
                node_tree_custom=custom_properties(tree),
                custom=custom_properties(material),cycles=properties(material.cycles) if hasattr(material,"cycles") else None,
                nodes=nodes,links=[dict(source=l.from_node.name,source_socket=l.from_socket.identifier,
                    target=l.to_node.name,target_socket=l.to_socket.identifier) for l in tree.links] if tree else [],
                legacy_readable_description=self._legacy(material),
                classification={"status":"not_attempted","raw_inventory_is_not_lossless_transfer_qualification":True})
            self.account_expansion(result)
            result=compact_material(result,self.metadata)
            self.account(result,"material",key)
            self.materials[key],self.material_objects[key]=result,material
            return key
        finally:
            if tree:
                for node in tree.nodes:
                    if node.type=="TEX_IMAGE" and node.image:self.releaser.release(node.image)

    def appearance(self,source,actual):
        key="a"+str(int(source.as_pointer()))
        render=self.material(actual)
        if key not in self.appearances:
            with self.hash_scope():digest=self.native.graph(source)
            self.appearances[key]=dict(identity=ref(source),native_graph_sha256=digest,
                                       actual_render_material=render,custom=custom_properties(source))
            self.account(self.appearances[key],"appearance",key)
        elif self.appearances[key]["actual_render_material"]!=render:
            raise RuntimeError("Appearance source changed its actual render material")
        return key,render


def write_bounded(path,value,limit=MAX_JSON_BYTES):
    path=Path(path);partial=path.with_name(path.name+".partial")
    if path.exists() or partial.exists():raise ValueError("Preserve previous inventory output")
    count=0
    with partial.open("xb",buffering=65536) as stream:
        for chunk in json.JSONEncoder(ensure_ascii=True,allow_nan=False,separators=(",",":")).iterencode(value):
            block=chunk.encode("utf-8")
            if count+len(block)>limit:raise InventoryLimit("Shield inventory exceeds16MiB; partial preserved")
            stream.write(block);count+=len(block)
    partial.rename(path)
    return count


def collect_shields(capture,selected,inventory):
    cases,objects={},{}
    for key,case in selected.items():
        inventory.current=dict(case=key)
        if case["role"]!="shield":raise RuntimeError("Shield case has a different camera role")
        rows={}
        for name in sorted(case["objects"]):
            if case["groups"][name]!="shield":continue
            inventory.current=dict(case=key,object=name)
            obj=capture.sources[name]
            if len(case["slots"][name])!=len(obj.material_slots):
                raise RuntimeError("Camera-role source slot population changed")
            if len(obj.material_slots)>MAX_ITEMS:raise InventoryLimit("Camera-role material slot population exceeded")
            if name not in objects:objects[name]=mesh_description(obj)
            slots=[]
            for index,source in enumerate(case["slots"][name]):
                if source is None:slots.append(dict(index=index,appearance=None,render=None));continue
                actual=capture.materials.get(source.as_pointer())
                inventory.current=dict(case=key,object=name,slot=index,source=ref(source),actual=ref(actual))
                if actual is None:raise RuntimeError("Constructor did not create actual PBR/AOV material")
                appearance,render=inventory.appearance(source,actual)
                slots.append(dict(index=index,appearance=appearance,render=render,
                    source_slot_link_at_inventory=obj.material_slots[index].link))
            rows[name]=slots
        if not rows:raise RuntimeError("Shield case has no camera-role objects")
        cases[key]=dict(role="shield",ordered_slots=rows)
    return cases,objects


def inventory_attempt(out,capture,inventory,collect,source_bookend,publish=None,context=None):
    """Preserve the primary error; original final guard also runs on failure."""
    before=after=None;stage="source_guard_before"
    try:
        before=capture.verify()
        stage="collection"
        value=collect()
        stage="source_guard_after"
        after=capture.verify()
        if before!=after:raise RuntimeError("Original source guard changed during inventory")
        stage="source_bookend"
        source_bookend()
        stage="publication"
        if publish is not None:publish(value,before,after)
        return value,before,after
    except BaseException as error:
        guard_error=bookend_error=None
        if after is None:
            try:after=capture.verify()
            except BaseException as failure:guard_error=type(failure).__name__+": "+str(failure)[:2048]
        try:source_bookend()
        except BaseException as failure:bookend_error=type(failure).__name__+": "+str(failure)[:2048]
        report=dict(schema="cat-shield-inventory-failure/1",stage=stage,source_context=context,
            error=type(error).__name__+": "+str(error)[:2048],
            progress=inventory.progress(),source_guard_before=before,source_guard_after=after,
            source_guard_equal=after==before if after is not None else False,
            source_guard_error=guard_error,source_bookend_error=bookend_error,
            classification="Failed inventory; no transfer or rendering qualification",rgb_rendered=False)
        try:write_bounded(Path(out)/"FAILURE.json",report,limit=256*1024)
        except BaseException as failure:
            print("Failure receipt error: "+type(failure).__name__+": "+str(failure)[:2048],file=sys.stderr,flush=True)
        raise


def execution_attempt(out,execution,operation,context,operation_stage):
    stage=operation_stage;value=None
    try:
        value=operation();stage="execution_inputs_after_"+operation_stage
        execution.verify("after_"+operation_stage)
        context["execution_inputs"]=execution.receipt()
        return value
    except BaseException as error:
        verification_error=None
        try:execution.verify(operation_stage+"_error")
        except BaseException as failure:verification_error=type(failure).__name__+": "+str(failure)[:2048]
        context["execution_inputs"]=execution.receipt()
        guard=dict(status="unavailable_no_completed_capture")
        if value is not None and callable(getattr(value,"verify",None)):
            try:guard=dict(status="executed",result=value.verify())
            except BaseException as failure:guard=dict(status="failed",error=type(failure).__name__+": "+str(failure)[:2048])
        report=dict(schema="cat-shield-inventory-failure/1",stage=stage,source_context=context,
            error=type(error).__name__+": "+str(error)[:2048],execution_close_error=verification_error,
            original_source_guard=guard,rgb_rendered=False)
        try:write_bounded(Path(out)/"FAILURE.json",report,limit=256*1024)
        except BaseException as failure:
            print("Constructor failure receipt error: "+type(failure).__name__+": "+str(failure)[:2048],file=sys.stderr,flush=True)
        raise


def construct_with_execution(out,execution,construct,context):
    return execution_attempt(out,execution,construct,context,"constructor")


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out","scratch"):
        parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--cache",type=Path,default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0,str(HERE))
    import assembly_probe as assembly
    budget=assembly.await_budget(args.start_token)
    if budget>4*1024**3:raise RuntimeError("Shield inventory requires a hard cap at most4GiB")
    sources=assembly.committed_sources(args.source_ref)
    own_sources={}
    for path in (Path(__file__).resolve(),HERE/"execution_inputs.py"):
        relative=path.relative_to(ROOT).as_posix();raw=path.read_bytes()
        canonical=subprocess.check_output(["git","-C",str(ROOT),"show",args.source_ref+":"+relative],
            creationflags=subprocess.CREATE_NO_WINDOW)
        if raw.replace(b"\r\n",b"\n")!=canonical:raise RuntimeError("Uncommitted inventory helper: "+relative)
        own_sources[relative]=raw
        sources[relative]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    out,scratch=args.out.resolve(),args.scratch.resolve()
    work=(ROOT/"_work").resolve();native_work=work/"cataphract-full-variants-20261028"
    if (out==work or not out.is_relative_to(work) or scratch==native_work or not scratch.is_relative_to(native_work)
            or out==scratch or out.is_relative_to(scratch) or scratch.is_relative_to(out)
            or not args.cache.resolve().is_relative_to(work/"cataphract-fast-export-20261102")):
        raise ValueError("Separate owned inventory/scratch/cache paths required")
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError("Preserve previous inventory evidence")
    if scratch.exists() and any(scratch.iterdir()):raise ValueError("Owned scratch must start empty")
    from execution_inputs import ExecutionInputs
    try:execution=ExecutionInputs(ROOT,args.source_ref,"lance_walk")
    except BaseException as error:
        try:
            write_bounded(out/"FAILURE.json",dict(schema="cat-shield-inventory-failure/1",stage="execution_inputs_before_import",
                error=type(error).__name__+": "+str(error)[:2048],source_ref=args.source_ref,sources=sources,
                assets_loaded=False,rgb_rendered=False),limit=256*1024)
        except BaseException as failure:error.add_note("Execution input receipt error: "+str(failure)[:2048])
        raise
    context=dict(source_ref=args.source_ref,sources=sources,hard_job_bytes=budget,
                 execution_inputs=execution.receipt())
    started=time.monotonic()
    def bootstrap():
        import bpy
        import selective
        from source_refs import load_prepared
        from material_probe import material_description
        loadout=sys.modules["loadout"]
        prepared,preparation=load_prepared(args.cache,ROOT,loadout)
        catalog=json.loads((assembly.FROZEN/"inputs.json").read_text())
        item=next(x for x in catalog["actions"] if x["action"]=="lance_walk")
        return SimpleNamespace(selective=selective,native=loadout.n,prepared=prepared,preparation=preparation,
            catalog=catalog,item=item,Full=assembly.full_capture_class(selective.staged),description=material_description)
    state=execution_attempt(out,execution,bootstrap,context,"bootstrap")
    selective,native,prepared,preparation,catalog,item,Full=(state.selective,state.native,state.prepared,
        state.preparation,state.catalog,state.item,state.Full)
    before=time.monotonic()
    capture=construct_with_execution(out,execution,lambda:Full(item,scratch,prepared=prepared),context)
    constructed=time.monotonic()
    if len(capture.sources)!=170 or len(capture.cases)!=78 or capture.clones or capture.tiles or capture.rows:
        raise RuntimeError("Actual full170/78 constructor without snapshot/draw required")
    cache=selective.staged.efficient.speed_capture.cache
    factory=lambda:cache.policy.ScopedImageBuffers(native,cache.Images)
    releaser=cache.policy.ScopedImageBuffers(native,cache.Images)
    inventory=MaterialInventory(native,state.description,factory,releaser)
    def collect():
        yellow={x["key"] for x in json.loads((ROOT/"art/cataphract/review/variant_fit_finish_r114/shield_exception_receipt_C.json").read_text())["rows"] if x["color"]=="Yellow"}
        expected={"shield_"+str(x["index"]).zfill(2)+suffix for x in catalog["shields"]
            for suffix in (["","_black","_yellow"] if x["key"] in yellow else ["","_black"])}
        return collect_shields(capture,case_selection(capture,expected),inventory)
    def bookend():
        if assembly.committed_sources(args.source_ref)!= {k:v for k,v in sources.items() if k not in own_sources}:
            raise RuntimeError("Actual assembly inputs changed")
        if any((ROOT/key).read_bytes()!=value for key,value in own_sources.items()):
            raise RuntimeError("Shield inventory helper source changed")
        execution.verify("final_bookend")
    def publish(value,before_guard,after_guard):
        cases,objects=value
        result=dict(schema="cat-actual-full-shield-material-inventory/2",source_ref=args.source_ref,sources=sources,
            action="lance_walk",stage="Original full constructor frame, no snapshot/action advancement/render",
            source_count=170,case_count=78,shield_cases=cases,objects=objects,
            appearances=inventory.appearances,materials=inventory.materials,images=inventory.images,
            metadata=inventory.metadata.rows,
            coordinate_frames={str(pointer):dict(source=ref(source),derived=ref(derived),
                source_matrix_world=plain(source.matrix_world),derived_matrix_world=plain(derived.matrix_world))
                for pointer,(source,derived) in capture.coordinates.items()},
            preparation=preparation,source_guard_before=before_guard,source_guard_after=after_guard,
            execution_inputs=execution.receipt(),
            construction_seconds=constructed-before,total_seconds=time.monotonic()-started,
            clean_image_release=releaser.report(),node_cap=MAX_NODES,json_cap=MAX_JSON_BYTES,
            progress=inventory.progress(),logical_expanded_cap=MAX_EXPANDED_BYTES,
            classification="Not attempted; unsupported RNA subtrees remain explicit",
            transfer_qualified=False,rgb_rendered=False,source_assets_written=False)
        size=write_bounded(out/"SHIELD_INVENTORY.json",result)
        print(json.dumps(dict(inventory=str(out/"SHIELD_INVENTORY.json"),bytes=size,
            appearances=len(inventory.appearances),render_materials=len(inventory.materials),images=len(inventory.images))),flush=True)
    context["execution_inputs"]=execution.receipt()
    def close():
        try:bookend()
        finally:context["execution_inputs"]=execution.receipt()
    inventory_attempt(out,capture,inventory,collect,close,publish,context=context)


if __name__=="__main__":main()
