"""Experimental fixed-film effect of the saved native UV discrepancy.

Reuse the original variant worker's loader, five-pass controller, Cycles reader,
packet encoder, archives and teardown. Only owned tile UV values change.
The full raw cache gate remains FAILED; this worker cannot promote it.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
# The parent imports stdlib only. Native imports stay behind its hard START.
import variant_field_probe as parent
CASE="core_scale_steel"
FACES=(0,2,4,6)
TARGET="R50_Physics_Cataphract_R6_Front_Quarter_Armor"
TOKEN="4eecb0c09ff9950fb23b5fef5faaadb9f5b8d7b9a137ee9ff530db89a1264a3d"
UV="Fitted_armor_lamellae"
SHAPE=(16224,2)


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        while block:=stream.read(2**20):h.update(block)
    return h.hexdigest()


def uv_read(mesh,np):
    layer=mesh.uv_layers[UV]
    if len(layer.data)!=SHAPE[0]:raise RuntimeError("Exact16224 native UV corners required")
    values=np.empty(SHAPE,np.float32);layer.data.foreach_get("uv",values.ravel())
    if not np.isfinite(values).all():raise RuntimeError("Nonfinite native UV values")
    return values


def source_uvs(mesh,np):
    result=[]
    for layer in mesh.uv_layers:
        if len(layer.data)*8>64*2**20:raise RuntimeError("Source UV field exceeds64MiB")
        values=np.empty((len(layer.data),2),np.float32);layer.data.foreach_get("uv",values.ravel())
        result.append(dict(name=layer.name,active_render=layer.active_render,active_clone=layer.active_clone,
                           sha256=hashlib.sha256(values.tobytes()).hexdigest()))
    return result


def load_record(path,np,*,root=ROOT):
    path=Path(path).resolve(strict=True);work=(root/"_work").resolve()
    if not path.is_relative_to(work) or path.stat().st_size>64*2**20:
        raise ValueError("Owned bounded numeric oracle required")
    oracle_sha=sha(path)
    oracle=json.loads(path.read_text(encoding="utf-8"));meshes=oracle["phases"]["96"]
    row=meshes[TOKEN];case=oracle["cases"][CASE]
    if case["role"]!="core" or case["groups"][TOKEN]!="core" or TOKEN not in case["objects"]:
        raise RuntimeError("Wrong native target/case binding")
    if (len(row["uvs"])!=1 or row["uvs"][0]["name"]!=UV
            or row["uvs"][0]["active_render"]is not True or row["uvs"][0]["active_clone"]is not True
            or row["uvs"][0]["data"]["shape"]!=list(SHAPE) or row["uvs"][0]["data"]["dtype"]!="float32"):
        raise RuntimeError("Wrong native UV layer/shape/dtype")
    archive=(path.parent/"phase96.npz").resolve(strict=True)
    if not archive.is_relative_to(work) or archive.stat().st_size>128*2**20:
        raise ValueError("Owned bounded phase96 archive required")
    with zipfile.ZipFile(archive) as packed:
        entries=packed.infolist()
        if (len(entries)>4096 or sum(item.file_size for item in entries)>386*2**20
                or any(item.file_size>65*2**20 for item in entries)):
            raise RuntimeError("Native proof archive exceeds finite decompression budget")
    key="s"+str(sorted(meshes).index(TOKEN))+"_uv0"
    archive_sha=sha(archive)
    with np.load(archive,allow_pickle=False) as arrays:values=arrays[key]
    if values.shape!=SHAPE or values.dtype!=np.float32 or not np.isfinite(values).all():
        raise RuntimeError("Saved native UV values have wrong shape/dtype/finiteness")
    if hashlib.sha256(values.tobytes()).hexdigest()!=row["uvs"][0]["data"]["sha256"]:
        raise RuntimeError("Saved native UV SHA does not match oracle")
    if sha(path)!=oracle_sha or sha(archive)!=archive_sha:raise RuntimeError("Saved UV inputs changed while loading")
    return dict(uv=values,geometry=row,material=[slot["value"] for slot in case["phase96"][TOKEN]],
        uv_sha256=row["uvs"][0]["data"]["sha256"],shape=list(SHAPE),dtype="float32",
        files=[dict(path=str(p),bytes=p.stat().st_size,sha256=h) for p,h in ((path,oracle_sha),(archive,archive_sha))],array=key)


def without_uv(record):
    result=dict(record);result.pop("uvs",None);return result


class UVAdapter(parent.NativeVariantAdapter):
    """Original fixed-film adapter with a single owned UV-field boundary."""
    def __init__(self,cap,bpy,np,out,stage,*,baseline,candidate):
        super().__init__(cap,bpy,np,out,stage)
        self.old,self.new=load_record(baseline,np),load_record(candidate,np)
        if (without_uv(self.old["geometry"])!=without_uv(self.new["geometry"])
                or self.old["material"]!=self.new["material"]):
            raise RuntimeError("UV test inputs change geometry or material binding beyond UV")
        self.target_mesh=None;self.observed_uv=None;self.closing=False;self.uv_restored=False
        self.uv_write_started=False
        self.source_before=source_uvs(cap.sources[TARGET].data,np)
        repeats={}
        for index in range(3):
            if index:cap.snapshot(96)
            if cap.s.frame_current_final!=96:raise RuntimeError("Exact native fixed source phase96 required")
            repeats["repeat"+str(index)]=uv_read(cap.clones[TARGET].data,np)
        self.repeat_reports=[dict(index=i,sha256=hashlib.sha256(value.tobytes()).hexdigest(),
            versus_first=parent.numeric_comparison(value,repeats["repeat0"],np)) for i,value in enumerate(repeats.values())]
        self.np.savez_compressed(self.out/"SOURCE_UV_REPEATS.npz",**repeats)
        self.output_bytes+=(self.out/"SOURCE_UV_REPEATS.npz").stat().st_size
        if source_uvs(cap.sources[TARGET].data,np)!=self.source_before:raise RuntimeError("Original source UV changed during fixed-phase repeats")

    def non_uv(self):
        record=parent.mesh_receipt(self.target_mesh,self.np)
        record["attributes"].pop(UV,None)
        return record

    def signature(self):
        if self.non_uv()!=self.non_uv_before:raise RuntimeError("Non-UV target geometry/normals/triangles changed")
        return parent.digest(dict(scene=super().signature(),UV_sha256=hashlib.sha256(uv_read(self.target_mesh,self.np).tobytes()).hexdigest()))

    def prepare(self):
        from native_scale_probe import PixelScale
        from view_batch import plan_batches
        from eevee_batch_probe import stage_without_render
        from image_residency import ImageResidency
        from shield_cache_probe import mesh_record,material_record
        cap,bpy,np=self.cap,self.bpy,self.np
        self.expected_view_layer=bpy.context.view_layer.as_pointer();self.assert_active_context()
        if tuple(cap.render_keys)!=(CASE,) or TARGET not in cap.base_cases[CASE]["objects"]:
            raise RuntimeError("Exact selected core case/native target required")
        case=cap.base_cases[CASE]
        actual=mesh_record(cap.clones[TARGET].data,cap.points[TARGET],cap.triangles[TARGET],np,{},"target")
        if without_uv(actual)!=without_uv(self.old["geometry"]):raise RuntimeError("Live target differs from saved non-UV geometry")
        flags=lambda record:[{key:value for key,value in layer.items() if key!="data"} for layer in record["uvs"]]
        if flags(actual)!=flags(self.old["geometry"]):raise RuntimeError("Live UV layer/active binding differs")
        materials=[material_record(cap,material) for material in case["slots"][TARGET]]
        if materials!=self.old["material"]:raise RuntimeError("Live native material/AOV/effective coordinate binding differs")
        self.entries=[CASE+"__face_"+str(face) for face in FACES]
        for entry in self.entries:
            for name in sorted(case["objects"]):
                for material in case["slots"][name]:
                    if material:cap.tile_material(entry,material)
        identity=lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer()) for s in bpy.data.scenes))
        self.images=ImageResidency(lambda:bpy.data.images,lambda:cap.images.keys,lambda:cap.s,
            materials_getter=lambda:bpy.data.materials,main_identity=identity)
        image_before=self.images.begin_bookend()
        self.camera=PixelScale(cap);cap.restore_single();self.camera.set(2)
        self.boxes=cap._boxes(self.entries)
        plans=plan_batches(self.boxes,width=1024,max_pixels=2**20,max_entries=4)
        if len(plans)!=1 or len(plans[0].placements)!=4:raise RuntimeError("Exactly four fixed native film placements required")
        self.plan=plans[0];self.layout=cap._field_layout()
        group=[entry for entry,_,_ in self.plan.placements];cap._stage_pool(group)
        stage_without_render(cap,lambda:cap._render_arm(self.plan,self.boxes,"pbr2x",{entry:i for i,entry in enumerate(group)}),lambda:None)
        for index,entry in enumerate(group):
            ob=cap.tiles[index][TARGET]
            self.targets.append(dict(object=ob,data=ob.data,entry=entry))
        meshes={row["data"].as_pointer():row["data"] for row in self.targets}
        if len(meshes)!=1:raise RuntimeError("One original shared case mesh required")
        self.target_mesh=next(iter(meshes.values()))
        protected={ob.data.as_pointer() for ob in (*cap.sources.values(),*cap.clones.values()) if ob.data}
        if (self.target_mesh.as_pointer() in protected or self.target_mesh not in [entry[0] for entry in cap.tile_geometry.values()]):
            raise RuntimeError("UV writes require an exclusively pool-owned derived mesh")
        self.observed_uv=uv_read(self.target_mesh,np)
        self.non_uv_before=self.non_uv()
        self.apply(False)
        binding=self.binding_receipt()
        uv_path=self.out/"UV_INPUTS.npz"
        np.savez_compressed(uv_path,baseline=self.old["uv"],candidate=self.new["uv"],observed=self.observed_uv)
        self.output_bytes+=uv_path.stat().st_size
        return dict(target=TARGET,case=CASE,faces=FACES,UV=UV,original_pbr_scale=2,samples=64,
            inputs=[{key:value for key,value in record.items() if key not in ("uv","geometry")} for record in (self.old,self.new)],
            UV_delta=parent.numeric_comparison(self.new["uv"],self.old["uv"],np),source_UV_repeats=self.repeat_reports,
            source_UV_before=self.source_before,observed_UV_sha256=hashlib.sha256(self.observed_uv.tobytes()).hexdigest(),
            plan=dict(width=self.plan.width,height=self.plan.height,placements=list(self.plan.placements)),
            non_UV_geometry=self.non_uv_before,image_bookend_before=image_before,binding=binding,
            archived_UVs=dict(file=uv_path.name,sha256=sha(uv_path)),
            full_cached_raw_gate="FAILED; never relaxed or promoted by this experiment")

    def binding_receipt(self):
        mesh=self.target_mesh
        owners=[ob.as_pointer() for ob in self.bpy.data.objects if ob.data==mesh]
        expected={row["object"].as_pointer() for row in self.targets}
        if mesh.users!=4 or set(owners)!=expected:raise RuntimeError("Target mesh has foreign or unexpected users")
        rows=[]
        for row in self.targets:
            ob=row["object"]
            expected_mats=[self.cap.tile_material(row["entry"],material)[0] if material else None
                for material in self.cap.base_cases[CASE]["slots"][TARGET]]
            if (ob.as_pointer() not in self.cap._owned["objects"] or ob.data!=mesh or ob.parent
                    or ob.modifiers or ob.constraints or mesh.shape_keys or mesh.use_fake_user or ob.instance_type!="NONE"
                    or ob.is_modified(self.cap.s,"RENDER") or [s.material for s in ob.material_slots]!=expected_mats
                    or any(slot.link!="DATA" for slot in ob.material_slots)):
                raise RuntimeError("Native tile binding changed")
            rows.append(dict(entry=row["entry"],object=ob.as_pointer(),data=mesh.as_pointer(),users=mesh.users,
                material_slots=[(slot.link,slot.material.as_pointer() if slot.material else None) for slot in ob.material_slots]))
        return dict(rows=rows,distinct_data_ids=1)

    def set_uv(self,values):
        self.assert_source_uv()
        if self.non_uv()!=self.non_uv_before:raise RuntimeError("Non-UV geometry changed before assignment")
        self.uv_write_started=True
        self.target_mesh.uv_layers[UV].data.foreach_set("uv",values.ravel())
        self.target_mesh.update();self.bpy.context.view_layer.update()
        readback=uv_read(self.target_mesh,self.np)
        after=self.non_uv()
        if after!=self.non_uv_before:
            changed={key:dict(before=self.non_uv_before[key],after=after[key]) for key in after if after[key]!=self.non_uv_before[key]}
            (self.out/"NON_UV_MUTATION.json").write_text(json.dumps(changed,indent=2,allow_nan=False),encoding="utf-8")
            raise RuntimeError("UV assignment mutated non-UV fields: "+str(sorted(changed)))
        if readback.tobytes()!=values.tobytes():raise RuntimeError("Actual UV RNA readback differs")
        self.assert_source_uv()

    def assert_source_uv(self):
        if source_uvs(self.cap.sources[TARGET].data,self.np)!=self.source_before:
            raise RuntimeError("Original source UV changed")

    def apply(self,candidate):
        if type(candidate)is not bool:raise ValueError("Explicit UV reference/candidate flag required")
        self.set_uv(self.new["uv"] if candidate else self.old["uv"])

    def restore(self):
        if self.target_mesh is None or self.observed_uv is None:return
        self.set_uv(self.observed_uv if self.closing else self.old["uv"])
        if self.closing:self.uv_restored=True

    def close(self):
        self.closing=True
        result=super().close()
        if "UV_source_and_inputs" not in result["steps"]:
            try:
                self.assert_source_uv()
                for record in (self.old,self.new):
                    for item in record["files"]:
                        if sha(Path(item["path"]))!=item["sha256"]:raise RuntimeError("Saved UV proof input changed")
                if self.uv_write_started and not self.uv_restored:raise RuntimeError("Owned tile UV not restored before pool release")
                result["steps"]["UV_source_and_inputs"]=dict(source_UV_unchanged=True,artifact_SHAs_unchanged=True,
                    observed_owned_UV_restored_before_release=self.uv_restored)
            except BaseException as error:result["complete"]=False;result["errors"].append("UV final: "+repr(error))
        return result


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out","scratch","cache"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--baseline-oracle",type=Path,required=True)
    parser.add_argument("--candidate-oracle",type=Path,required=True)
    options=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    def factory(cap,bpy,np,out,stage):
        return UVAdapter(cap,bpy,np,out,stage,baseline=options.baseline_oracle,candidate=options.candidate_oracle)
    return parent.run_probe(options,cases=(CASE,),faces=FACES,target=TARGET,adapter_factory=factory,
        extra_sources=(Path(__file__),HERE/"shield_cache_probe.py"),experiment="saved-native-uv")


if __name__=="__main__":main()
