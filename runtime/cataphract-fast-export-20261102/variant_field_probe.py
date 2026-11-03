"""Finite original-PBR material union experiment, no pool/default promotion.

Five unchanged-film renders, four contexts, one phase and one complete target
mesh. Native DATA identity and source-qualified instancing eligibility are
observed; the hardware BLAS cache is not exposed by this worker.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CASES=("core_scale_steel","core_scale_fire_gilded")
FACES=(0,4)
TARGET="Cataphract_R9_Joined_Poll_Face_Armor"
MAX_JOB_BYTES=21*2**28
SEQUENCE=(("reference_first",False),("reference_repeat",False),
          ("candidate_first",True),("candidate_repeat",True),("reference_bookend",False))
MAX_OUTPUT_BYTES=256*2**20


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()


def validate_budget(value):
    if type(value) is not int or not 0<value<=MAX_JOB_BYTES:
        raise RuntimeError("Finite variant experiment requires at most5.25GiB hard Job")
    return value


def publish(out,result):
    path=Path(out)/"COMPARISON.json";pending=path.with_suffix(".pending")
    pending.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8");pending.replace(path)


def numeric_comparison(a,b,np):
    if a.shape!=b.shape or a.dtype!=np.float32 or b.dtype!=np.float32:
        raise ValueError("Matching original float32 field shapes required")
    finite=np.isfinite(a)&np.isfinite(b)
    delta=np.abs(a[finite].astype(np.float64)-b[finite])
    return dict(elements=int(a.size),float32_bit_changes=int(np.count_nonzero(a.view(np.uint32)!=b.view(np.uint32))),
        finite_pairs=int(finite.sum()),nonfinite_pattern_changes=int(np.count_nonzero(np.isfinite(a)!=np.isfinite(b))),
        maximum_absolute=float(delta.max()) if delta.size else 0.,mean_absolute=float(delta.mean()) if delta.size else 0.)


def compare_payloads(current,reference,np,decode):
    result=dict(raw_fields={},contexts={},strict_all_fields_equal=True)
    for name in ("rgba","aid","weight","team_aov"):
        row=numeric_comparison(current["fields"][name],reference["fields"][name],np)
        result["raw_fields"][name]=row
        result["strict_all_fields_equal"] &= row["float32_bit_changes"]==0
    for key,record in current["records"].items():
        old=reference["records"][key]
        if record["origin"]!=old["origin"]:raise RuntimeError("Fixed native crop origin changed")
        h,raw=decode(record["packet"]);oh,oraw=decode(old["packet"])
        active=record["rgba"][:,:,3]>0;was=old["rgba"][:,:,3]>0
        result["contexts"][key]=dict(occupancy_changes=int(np.count_nonzero(active!=was)),
            alpha=numeric_comparison(record["rgba"][:,:,3],old["rgba"][:,:,3],np),
            depth=numeric_comparison(record["depth"],old["depth"],np),
            authored_team_coverage=numeric_comparison(record["team"],old["team"],np),
            packet_byte_equal=record["packet"]==old["packet"],native_layer_header_equal=h==oh,
            native_layer_payload_equal=raw==oraw,
            native_layer_payload_byte_changes=int(np.count_nonzero(np.frombuffer(raw,np.uint8)!=np.frombuffer(oraw,np.uint8)))
                if len(raw)==len(oraw) else None)
    return result


class VariantFieldExperiment:
    """Finite control flow; adapter owns actual native state and cleanup."""
    def __init__(self,adapter,out,stage):self.adapter,self.out,self.stage=adapter,Path(out),stage

    def run(self):
        result=dict(complete=False,passes=[],errors=[],restoration_errors=[],promoted=False,
            quality_equivalence_verified=False,hardware_blas_observed=False,complete_bank=False,
            composition=dict(performed=False,reason="Only four core-role contexts; native three-role horse/shield layers are not sampled"))
        reference=candidate=payload=None
        try:
            result["preflight"]=self.adapter.prepare()
            original=self.adapter.signature();expected_candidate=None
            for label,is_candidate in SEQUENCE:
                if self.adapter.signature()!=original:raise RuntimeError("Reference scene failed restoration before arm")
                primary=None
                try:
                    self.adapter.apply(is_candidate)
                    expected=self.adapter.signature()
                    if is_candidate:
                        if expected_candidate is None:expected_candidate=expected
                        elif expected!=expected_candidate:raise RuntimeError("Candidate scene changed between repeats")
                    elif expected!=original:raise RuntimeError("Reference scene changed before render")
                    self.stage("before_variant_render",label=label,candidate=is_candidate)
                    payload,report=self.adapter.render()
                    if self.adapter.signature()!=expected:raise RuntimeError("Actual fixed scene changed during render")
                    row=dict(label=label,candidate=is_candidate,scene_sha256=expected,report=report,
                        bindings=self.adapter.binding_receipt(),archive=self.adapter.archive(label,payload))
                    if reference is None:reference=payload
                    else:row["versus_reference_first"]=self.adapter.compare(payload,reference)
                    if label=="candidate_first":candidate=payload
                    elif label=="candidate_repeat":row["versus_candidate_first"]=self.adapter.compare(payload,candidate)
                    result["passes"].append(row);publish(self.out,result)
                    self.stage("after_variant_render",label=label,candidate=is_candidate)
                except BaseException as error:
                    primary=error;raise
                finally:
                    try:self.adapter.restore()
                    except BaseException as restore_error:
                        if primary is not None:raise BaseExceptionGroup("Variant arm and binding restoration failed",[primary,restore_error])
                        raise
                if self.adapter.signature()!=original:raise RuntimeError("Reference scene failed exact post-arm restoration")
                if label=="candidate_repeat":candidate=None
                payload=None
            result["complete"]=True
        except BaseException as error:
            result["errors"].append(repr(error))
            try:(self.out/"FAILED.log").write_text(traceback.format_exc(),encoding="utf-8")
            except Exception as log_error:result["failure_log_error"]=repr(log_error)
        finally:
            reference=candidate=payload=None
            try:result["cleanup"]=self.adapter.close()
            except BaseException as error:result["restoration_errors"].append(repr(error))
            if result["restoration_errors"] or result.get("cleanup",{}).get("complete") is not True:result["complete"]=False
            publish(self.out,result)
        return result


def mesh_receipt(mesh,np):
    """Read native complete derived mesh fields; no generic RNA copying."""
    def field(collection,key,width=1,dtype=None):
        values=np.empty(len(collection)*width,dtype or np.float32);collection.foreach_get(key,values)
        return dict(count=len(collection),width=width,dtype=str(values.dtype),sha256=hashlib.sha256(values.tobytes()).hexdigest())
    result=dict(vertices=field(mesh.vertices,"co",3),edges=field(mesh.edges,"vertices",2,np.int32),
        loops=field(mesh.loops,"vertex_index",dtype=np.int32),polygons={},attributes={},
        uv_layers=[(layer.name,bool(layer.active_render)) for layer in mesh.uv_layers],
        settings={key:(list(getattr(mesh,key)) if key.startswith("texspace_") else getattr(mesh,key))
            for key in ("has_custom_normals","normals_domain","use_auto_texspace","texspace_location","texspace_size") if hasattr(mesh,key)})
    for key,dtype in (("loop_start",np.int32),("loop_total",np.int32),("material_index",np.int32),("use_smooth",np.bool_)):
        result["polygons"][key]=field(mesh.polygons,key,dtype=dtype)
    mesh.calc_loop_triangles()
    result["triangles"]=field(mesh.loop_triangles,"vertices",3,np.int32)
    result["triangle_loops"]=field(mesh.loop_triangles,"loops",3,np.int32)
    result["corner_normals"]=field(mesh.corner_normals,"vector",3)
    for attribute in mesh.attributes:
        row=dict(type=attribute.data_type,domain=attribute.domain,count=len(attribute.data),fields={})
        if len(attribute.data):
            for prop in attribute.data[0].bl_rna.properties:
                if prop.identifier=="rna_type" or prop.type not in ("BOOLEAN","INT","FLOAT"):continue
                width=prop.array_length if prop.is_array else 1
                if not 1<=width<=16:raise RuntimeError("Unsupported native attribute numeric width: "+attribute.name)
                row["fields"][prop.identifier]=field(attribute.data,prop.identifier,width,
                    {"BOOLEAN":np.bool_,"INT":np.int32,"FLOAT":np.float32}[prop.type])
            if not row["fields"]:raise RuntimeError("Unsupported nonnumeric native attribute: "+attribute.name)
        result["attributes"][attribute.name]=row
    return result


def base_geometry(receipt):
    result=dict(receipt);result["attributes"]={k:v for k,v in receipt["attributes"].items() if not k.startswith("CAT_Native_Coord_")}
    return result


class NativeVariantAdapter:
    def __init__(self,cap,bpy,np,out,stage):
        self.cap,self.bpy,self.np,self.out,self.stage=cap,bpy,np,Path(out),stage
        self.owner=self.mesh=self.camera=self.layout=self.images=None
        self.targets=[];self.plan=self.boxes=None;self.output_bytes=0
        self.close_result=None;self.render_attempts=0
        self.mesh_owned=False;self.original_mesh_ids=set()
        self.expected_view_layer=None

    def assert_active_context(self):
        context=self.bpy.context
        if (context.scene!=self.cap.s or context.view_layer.as_pointer()!=self.expected_view_layer
                or context.view_layer.as_pointer() not in {layer.as_pointer() for layer in self.cap.s.view_layers}):
            raise RuntimeError("Active render Scene/viewLayer differs from prepared native context")

    def signature(self):
        from eevee_batch_probe import scene_signature
        from hybrid_probe import shader_signature
        from samefilm_probe import render_state
        flags=("visible_camera","visible_shadow","visible_diffuse","visible_glossy","visible_transmission",
               "visible_volume_scatter","is_shadow_catcher","is_holdout")
        channels=[dict(pointer=ob.as_pointer(),color=list(ob.color),flags={k:getattr(ob,k) for k in flags if hasattr(ob,k)})
                  for ob in self.cap.s.objects]
        self.assert_active_context()
        return digest(dict(scene=scene_signature(self.cap,shader_signature),native=render_state(self.cap),channels=channels,
            active_scene=self.bpy.context.scene.as_pointer(),active_view_layer=self.bpy.context.view_layer.as_pointer(),
            source_frame=float(self.cap.s.frame_current_final),
            persistent_data=self.cap.s.render.use_persistent_data))

    def prepare(self):
        from variant_materials import VariantMaterials,eligibility,material_state
        from native_scale_probe import PixelScale
        from view_batch import plan_batches
        from eevee_batch_probe import stage_without_render
        from image_residency import ImageResidency
        cap,bpy,np=self.cap,self.bpy,self.np
        self.expected_view_layer=bpy.context.view_layer.as_pointer();self.assert_active_context()
        if tuple(cap.render_keys)!=CASES:raise RuntimeError("Exact two native core cases required")
        for key in CASES:
            case=cap.base_cases[key]
            if TARGET not in case["objects"] or case["groups"][TARGET]!=case["role"] or len(case["slots"][TARGET])!=1:
                raise RuntimeError("Target must be original visible one-slot head armor in both cases")
        if (len(cap.clones[TARGET].data.vertices),len(cap.triangles[TARGET]))!=(36670,72728):
            raise RuntimeError("Exact approved heavy head-armor geometry required")
        self.entries=[key+"__face_"+str(face) for key in CASES for face in FACES]
        # All material IDs must predate the strict Variant transaction; no mesh
        # owns these derived tile materials until native pool staging below.
        for entry in self.entries:
            case=cap.base_cases[cap.entry_views[entry][0]]
            for name in sorted(case["objects"]):
                for source in case["slots"][name]:
                    if source:cap.tile_material(entry,source)
        choices=[(cap.tile_material(key+"__face_0",cap.base_cases[key]["slots"][TARGET][0])[0],) for key in CASES]
        if any(m.users!=0 for choice in choices for m in choice):raise RuntimeError("Precreated target materials must have no mesh users")
        eligibility_rows=[]
        for key,choice in zip(CASES,choices):
            material=choice[0];counts={}
            for node in material.node_tree.nodes:counts[node.type]=counts.get(node.type,0)+1
            row=dict(case=key,material=material.name,pointer=material.as_pointer(),node_types=counts,
                original_graph_sha256=digest(material_state(material)),
                image_flags=[dict(node=n.name,pointer=n.image.as_pointer(),name=n.image.name,
                    source=n.image.source,packed=n.image.packed_file is not None,dirty=bool(n.image.is_dirty),
                    multiview=bool(n.image.is_multiview),stereo=bool(n.image.is_stereo_3d),
                    colorspace=n.image.colorspace_settings.name,alpha_mode=n.image.alpha_mode)
                    for n in material.node_tree.nodes if getattr(n,"image",None) is not None],
                uv_nodes=[dict(node=n.name,uv_map=n.uv_map,from_instancer=bool(n.from_instancer))
                    for n in material.node_tree.nodes if n.type=="UVMAP"],
                linked_texture_coordinates=[dict(node=n.name,output=s.name) for n in material.node_tree.nodes
                    if n.type=="TEX_COORD" for s in n.outputs if s.is_linked])
            try:
                accepted=eligibility(material);row["eligible"]=True;row["z_recipe"]=accepted["z_recipe"]
            except BaseException as error:row["eligible"],row["error"]=False,repr(error)
            eligibility_rows.append(row)
        (self.out/"TARGET_PREFLIGHT.json").write_text(json.dumps(dict(target=TARGET,choices=eligibility_rows,
            gpu_render_attempts=0),indent=2),encoding="utf-8")
        if not all(row["eligible"] for row in eligibility_rows):
            raise RuntimeError("Target shader eligibility refused before GPU; inspect TARGET_PREFLIGHT.json")
        identity=lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer()) for s in bpy.data.scenes))
        self.images=ImageResidency(lambda:bpy.data.images,lambda:cap.images.keys,lambda:cap.s,
            materials_getter=lambda:bpy.data.materials,main_identity=identity)
        image_before=self.images.begin_bookend()
        self.owner=VariantMaterials(bpy.data,choices,bpy=bpy,on_stage=lambda name:self.stage("variant_helper",step=name))
        material=self.owner.build()
        self.original_mesh_ids={mesh.as_pointer() for mesh in bpy.data.meshes}
        self.mesh=cap.clones[TARGET].data.copy()  # Full UV/custom-normal/all-layer native copy.
        protected={o.data.as_pointer() for o in (*cap.sources.values(),*cap.clones.values()) if o.data}
        if (self.mesh.users!=0 or self.mesh.as_pointer() in protected|self.original_mesh_ids
                or self.mesh.as_pointer() not in {mesh.as_pointer() for mesh in bpy.data.meshes}):
            raise RuntimeError("Candidate must own a new complete unused mesh")
        self.mesh_owned=True
        if len(self.mesh.materials)!=1:raise RuntimeError("Candidate source is not one-slot")
        self.mesh.materials[0]=material
        for key in CASES:cap._coordinate_attributes(TARGET,self.mesh,cap.base_cases[key])
        candidate_geometry=mesh_receipt(self.mesh,np)
        required=set(self.owner.proof()["required_coordinate_attributes"])
        if not required<=set(candidate_geometry["attributes"]):raise RuntimeError("Both branches' coordinate attribute union missing")
        self.camera=PixelScale(cap);cap.restore_single();self.camera.set(2)
        self.boxes=cap._boxes(self.entries)
        plans=plan_batches(self.boxes,width=1024,max_pixels=2**20,max_entries=4)
        if len(plans)!=1 or len(plans[0].placements)!=4:raise RuntimeError("One identical four-context film required")
        self.plan=plans[0];self.layout=cap._field_layout()
        group=[entry for entry,_,_ in self.plan.placements];cap._stage_pool(group)
        stage_without_render(cap,lambda:cap._render_arm(self.plan,self.boxes,"pbr2x",{entry:i for i,entry in enumerate(group)}),lambda:None)
        for index,entry in enumerate(group):
            ob=cap.tiles[index][TARGET];case,_=cap.entry_views[entry]
            if len(ob.material_slots)!=1 or ob.material_slots[0].material!=choices[CASES.index(case)][0]:
                raise RuntimeError("Reference target material differs from exact original tuple")
            self.targets.append(dict(object=ob,data=ob.data,color=tuple(ob.color),entry=entry,index=CASES.index(case)))
        reference_ids={row["data"].as_pointer() for row in self.targets}
        if len(reference_ids)!=2 or any(sum(other["data"]==row["data"] for other in self.targets)!=2 for row in self.targets):
            raise RuntimeError("Reference target must have exactly two DATA meshes with two actual context users each")
        references=[]
        for pointer in sorted(reference_ids):
            mesh=next(row["data"] for row in self.targets if row["data"].as_pointer()==pointer)
            receipt=mesh_receipt(mesh,np)
            if base_geometry(receipt)!=base_geometry(candidate_geometry):raise RuntimeError("Complete target geometry/UV/normals/attributes differ")
            for name,attribute in receipt["attributes"].items():
                if name.startswith("CAT_Native_Coord_") and candidate_geometry["attributes"].get(name)!=attribute:
                    raise RuntimeError("Baked original coordinate attribute differs from candidate union")
            references.append(dict(pointer=pointer,geometry_sha256=digest(receipt),users=mesh.users))
        eligibility=self.binding_receipt()
        self.apply(True);candidate_binding=self.binding_receipt();self.restore()
        if candidate_binding["distinct_data_ids"]!=1:raise RuntimeError("Candidate DATA sharing failed")
        self.reference_signature=self.signature()
        return dict(target=TARGET,vertices=36670,triangles=72728,original_pbr_scale=2,samples=64,
            plan=dict(width=self.plan.width,height=self.plan.height,placements=list(self.plan.placements)),boxes=self.boxes,
            references=references,candidate_geometry_sha256=digest(candidate_geometry),
            union_coordinate_attributes=sorted(required),candidate_all_attribute_names=sorted(candidate_geometry["attributes"]),
            native_group_proof=self.owner.proof(),image_bookend_before=image_before,
            reference_binding=eligibility,candidate_binding=candidate_binding,hardware_blas_observed=False,
            source_eligibility="Blender4.4.0 Cycles object.cpp32-51/geometry.cpp75-90: unmodified DATA-bound shared object_data; per-object Color does not force modified geometry",
            numeric_output_limit_bytes=MAX_OUTPUT_BYTES)

    def binding_receipt(self):
        rows=[]
        for item in self.targets:
            ob=item["object"]
            row=dict(entry=item["entry"],object=ob.as_pointer(),data=ob.data.as_pointer(),users=ob.data.users,
                mesh_fake_user=bool(ob.data.use_fake_user),
                colors=list(ob.color),material_slots=[(s.link,s.material.as_pointer() if s.material else None) for s in ob.material_slots],
                modifiers=len(ob.modifiers),constraints=len(ob.constraints),parent=ob.parent.as_pointer() if ob.parent else None,
                shape_keys=ob.data.shape_keys.as_pointer() if ob.data.shape_keys else None,
                instance_type=ob.instance_type,is_modified=bool(ob.is_modified(self.cap.s,"RENDER")))
            if (row["users"]!=(4 if ob.data==self.mesh else 2) or row["mesh_fake_user"]
                    or row["modifiers"] or row["constraints"] or row["parent"] or row["shape_keys"]
                    or row["instance_type"]!="NONE" or row["is_modified"] or len(row["material_slots"])!=1
                    or row["material_slots"][0][0]!="DATA"):
                raise RuntimeError("Unsupported target Cycles instancing eligibility: "+item["entry"])
            rows.append(row)
        return dict(rows=rows,distinct_data_ids=len({r["data"] for r in rows}),hardware_blas_observed=False)

    def apply(self,candidate):
        if type(candidate) is not bool:raise ValueError("Explicit reference/candidate flag required")
        for row in self.targets:
            ob=row["object"];ob.data=self.mesh if candidate else row["data"]
            ob.color=((row["index"]/16,)+row["color"][1:]) if candidate else row["color"]
            if ob.data!=(self.mesh if candidate else row["data"]):raise RuntimeError("Actual native DATA assignment failed")
        self.bpy.context.view_layer.update()
        for row in self.targets:
            expected=((row["index"]/16,)+row["color"][1:]) if candidate else row["color"]
            if tuple(row["object"].color)!=expected:raise RuntimeError("Actual native selector Color RNA readback differs")

    def restore(self):self.apply(False)

    def render(self):
        cap,np=self.cap,self.np
        self.assert_active_context()
        if (cap.s.render.engine!="CYCLES" or cap.s.cycles.device!="GPU" or cap.s.cycles.samples!=64
                or cap.s.cycles.use_denoising or cap.s.cycles.use_adaptive_sampling or cap.s.render.threads!=2):
            raise RuntimeError("Original fixed64 native PBR settings changed")
        self.binding_receipt();cap.assert_render_isolation();self.render_attempts+=1
        began=time.monotonic();self.bpy.ops.render.render();rendered=time.monotonic();cap._render_calls+=1
        native=cap.reader.read_native({name:cap._owned_field(name) for name in ("rgba","zaid","weight","team")},(self.plan.width,self.plan.height))
        fields=dict(rgba=native.rgba,aid=native.aid,weight=native.weight,team_aov=native.team)
        records={}
        from native_packet import encode
        try:
            for entry,x,y in self.plan.placements:
                left,top,w,h=self.boxes[entry];crop=lambda value:value[y:y+h,x:x+w]
                rgba,aid,weight,team_aov=(crop(fields[n]) for n in ("rgba","aid","weight","team_aov"));alpha=rgba[:,:,3];active=alpha>0
                if (not all(np.isfinite(v).all() for v in (rgba,aid,weight,team_aov))
                        or np.any(alpha[[0,-1],:]>0) or np.any(alpha[:,[0,-1]]>0) or not np.all(weight[active]>0)):
                    raise RuntimeError("Native finite crop/AOV coverage contract failed: "+entry)
                depth=np.divide(aid,weight,out=np.full_like(alpha,np.inf),where=weight>0)
                eligible=np.divide(team_aov,weight,out=np.zeros_like(alpha),where=weight>0)
                if (not np.isfinite(depth[active]).all() or np.any(depth[active]<=0) or np.any(depth[active]>=65.534)
                        or not np.isfinite(eligible).all() or eligible.min()<-.0001 or eligible.max()>1.001):
                    raise RuntimeError("Native depth/team range contract failed: "+entry)
                team=np.clip(eligible,0,1)*alpha;packet,info=encode(rgba,depth,team,(left,top))
                records[entry]=dict(rgba=rgba,depth=depth,team=team,origin=(left,top),packet=packet,info=info)
        except BaseException as error:
            # Reader consumes scratch files. Preserve actual unmodified fields
            # before a crop/encoding failure can discard its only evidence.
            try:self._archive_fields("failed_attempt_"+str(self.render_attempts),fields)
            except BaseException as archive_error:raise BaseExceptionGroup("Native field validation and evidence both failed",[error,archive_error])
            raise
        return dict(fields=fields,records=records),dict(render_seconds=rendered-began,
            read_crop_encode_seconds=time.monotonic()-rendered,width=self.plan.width,height=self.plan.height,entries=4)

    def _archive_fields(self,label,fields):
        path=self.out/(label+"_native_fields.npz")
        if path.exists():raise FileExistsError("Preserve prior field evidence")
        self.np.savez_compressed(path,**fields);self.output_bytes+=path.stat().st_size
        if self.output_bytes>MAX_OUTPUT_BYTES:raise RuntimeError("Numeric experiment output exceeds256MiB bound")
        return path

    def archive(self,label,payload):
        path=self._archive_fields(label,payload["fields"])
        rows=[]
        for key,record in payload["records"].items():
            p=self.out/(label+"_"+key+".cly")
            if p.exists():raise FileExistsError("Preserve prior packet evidence")
            p.write_bytes(record["packet"]);self.output_bytes+=p.stat().st_size
            rows.append(dict(entry=key,file=p.name,sha256=hashlib.sha256(record["packet"]).hexdigest(),info=record["info"]))
        if self.output_bytes>MAX_OUTPUT_BYTES:raise RuntimeError("Numeric experiment output exceeds256MiB bound")
        return dict(raw_float32_fields=path.name,raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),packets=rows,
                    total_written_bytes=self.output_bytes)

    def compare(self,current,reference):
        from native_packet_read import decode
        return compare_payloads(current,reference,self.np,decode)

    def close(self):
        if self.close_result is not None:return self.close_result
        result=dict(complete=True,steps={},errors=[],render_attempts=self.render_attempts)
        def attempt(name,fn):
            try:
                value=fn()
                # Reject a reporting leak at its own step while continuing the
                # remaining cleanup. Never stringify native RNA or hide it with
                # a permissive JSON encoder.
                json.dumps(value,allow_nan=False)
                result["steps"][name]=value
            except BaseException as error:result["complete"]=False;result["errors"].append(name+": "+repr(error))
        attempt("restore_bindings",self.restore)
        attempt("source_guard",self.cap.verify)
        def release_mesh():
            if self.mesh is None:return dict(allocated=False)
            owners=[ob.as_pointer() for ob in self.bpy.data.objects if ob.data==self.mesh]
            pointer=self.mesh.as_pointer()
            if (not self.mesh_owned or pointer in self.original_mesh_ids
                    or pointer not in {mesh.as_pointer() for mesh in self.bpy.data.meshes}
                    or self.mesh.users!=0 or owners or self.mesh.use_fake_user):
                raise RuntimeError("Candidate mesh has unclassified ownership/external users; preserve ID")
            pointer=self.mesh.as_pointer();self.bpy.data.meshes.remove(self.mesh,do_unlink=False);self.mesh=None
            return dict(removed=pointer)
        attempt("candidate_mesh",release_mesh)
        if self.layout is not None:
            def restore_layout():
                self.cap._field_layout(self.layout)
                return dict(restored=True,slots=len(self.layout))
            attempt("field_layout",restore_layout)
        attempt("single_camera",self.cap.restore_single)
        if self.camera is not None:attempt("pixel_scale",self.camera.restore)
        def close_pool():
            value=self.cap.close()
            if value.get("complete") is not True:raise RuntimeError("Native pool ownership close incomplete")
            return value
        attempt("pool",close_pool)
        if self.owner is not None:
            def close_variant():
                value=self.owner.close()
                if value.get("whole_preflight") is not True:raise RuntimeError("Variant ownership close not qualified")
                return value
            attempt("variant_materials",close_variant)
        if self.images is not None:
            def verify_images():
                value=self.images.finish_bookend()
                if value.get("preserved") is not True:raise RuntimeError("Protected source images/bindings changed: "+json.dumps(value))
                return value
            attempt("source_images",verify_images)
        self.close_result=result;return result


def run_probe(args,*,cases=CASES,faces=FACES,target=TARGET,adapter_factory=NativeVariantAdapter,
              extra_sources=(),experiment="material-variant"):
    """Shared finite loader; adapters supply one four-context comparison."""
    cases,faces=tuple(cases),tuple(faces)
    if (not cases or len(cases)*len(faces)!=4 or len(set(cases))!=len(cases) or len(set(faces))!=len(faces)
            or any(type(face)is not int or not 0<=face<8 for face in faces)
            or not isinstance(target,str) or not target or not callable(adapter_factory)
            or experiment not in ("material-variant","saved-native-uv","derived-head-lod")):
        raise ValueError("Explicit four-context finite probe specification required")
    sys.path.insert(0,str(HERE))
    from hybrid_batch_probe import validate_paths,pin_sources,source_paths,StageLog,current_memory_sampler
    from execution_inputs import ExecutionInputs
    from material_probe import await_start
    out,scratch,cache=validate_paths(args.out,args.scratch,args.cache)
    extra=[Path(__file__),HERE/"variant_materials.py",HERE/"native_node_groups.py",HERE/"native_packet_read.py",
           HERE/"eevee_batch_probe.py",HERE/"execution_inputs.py",*extra_sources]
    pins=pin_sources(args.source_ref,paths=source_paths()+extra);execution=ExecutionInputs(ROOT,args.source_ref,"lance_walk")
    await_start(args.start_token);budget=validate_budget(json.loads(args.start_token.read_text())["jobCommitLimitBytes"])
    out.mkdir(parents=True,exist_ok=True);sample,startup=current_memory_sampler();stages=StageLog(out/"stages.jsonl",sample)
    cap=adapter=None;began=time.monotonic();result=dict(complete=False)
    def loaded():
        return [Path(m.__file__) for m in list(sys.modules.values()) if isinstance(getattr(m,"__file__",None),str)
                and Path(m.__file__).is_relative_to(ROOT) and Path(m.__file__).suffix==".py"]
    try:
        import bpy
        import numpy as np
        import hybrid_batch
        from source_refs import load_prepared
        from view_probe import verified_preparation
        from native_packet import encode
        pins.update(pin_sources(args.source_ref,paths=loaded()));loadout=sys.modules["loadout"]
        def hit_only(path,root,loadout,**kwargs):
            def refuse():raise RuntimeError("Existing prepared cache HIT required; cold discovery forbidden")
            return load_prepared(path,root,loadout,discovery_context_factory=refuse)
        identity=lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer()) for s in bpy.data.scenes))
        prepared,preparation=verified_preparation(hit_only,cache,ROOT,loadout,identity)
        if not preparation["first"]["hit"]:raise RuntimeError("Prepared cache must HIT")
        item=next(row for row in json.loads((ROOT/"art/cataphract/production/full_variants_20261028/inputs.json").read_text())["actions"] if row["action"]=="lance_walk")
        stages("before_constructor")
        cap=hybrid_batch.create_capture(item,scratch,selected=cases,prepared=prepared,encoder=encode,
            max_contexts=4,max_pixels=2**20,tile_width=1024,stage=stages)
        execution.verify("after-construction");pins.update(pin_sources(args.source_ref,paths=loaded()))
        stages("after_constructor");cap.snapshot(item["frames"][96]);execution.verify("after-snapshot")
        adapter=adapter_factory(cap,bpy,np,out,stages)
        result=VariantFieldExperiment(adapter,out,stages).run();result.update(preparation=preparation,source_frame=item["frames"][96])
    except BaseException as error:
        result["complete"],result["worker_error"]=False,repr(error)
        try:(out/"WORKER_FAILED.log").write_text(traceback.format_exc(),encoding="utf-8")
        except Exception as log_error:result["worker_log_error"]=repr(log_error)
    finally:
        if adapter is not None:
            result["cleanup"]=adapter.close()
            if result["cleanup"].get("complete") is not True:result["complete"]=False
        elif cap is not None:
            for name,fn in (("source_guard",cap.verify),("pool_cleanup",cap.close)):
                try:result[name]=fn()
                except BaseException as error:result["complete"],result[name+"_error"]=False,repr(error)
        try:
            pins.update(pin_sources(args.source_ref,paths=loaded()))
            if pin_sources(args.source_ref,paths=[ROOT/p for p in pins])!=pins:raise RuntimeError("Executed helper sources changed")
            execution.verify("final-close")
        except BaseException as error:result["complete"],result["source_input_error"]=False,repr(error)
        result.update(schema="cat-finite-material-variant-fields/1",source_ref=args.source_ref,source_files=pins,
            execution_inputs=execution.receipt(),cases=cases,faces=faces,phase=96,target=target,experiment=experiment,
            hard_job_limit_bytes=budget,memory_startup=startup,stage_memory=stages.summary(),
            worker_total_seconds=time.monotonic()-began,installed=False,promoted=False,quality_equivalence_verified=False,
            hardware_blas_observed=False)
        stages.close();publish(out,result)
    if not result["complete"]:raise RuntimeError("Finite variant field experiment incomplete; inspect COMPARISON.json")
    print(json.dumps(dict(comparison=str(out/"COMPARISON.json"),complete=True,quality_equivalence_verified=False)))
    return result


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out","scratch","cache"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    return run_probe(parser.parse_args(sys.argv[sys.argv.index("--")+1:]))


if __name__=="__main__":main()
