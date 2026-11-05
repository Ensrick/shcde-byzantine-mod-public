"""Same-render direct/stock field diagnostic; fixed original films8/20 twice.

No reference replacement, interner, full phase or composition qualification.
Root alone launches this separately admitted four-render experiment.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
ROOT=HERE.parents[1]
import catalogue_slice_probe as shared
from catalogue_film_scope import FilmScope,field_receipt
from hybrid_batch_probe import PacketSink

SCOPE=FilmScope.transport()
MAX_JOB_BYTES,RESIDENT_BYTES,MAX_SECONDS=shared.MAX_JOB_BYTES,shared.RESIDENT_BYTES,shared.MAX_SECONDS
PLAN_SHA="57f59c866306a7b86c97c0adb6400894abaadda3621c61b055dacb6ecb11a7c4"
POINTS={"horse_Chestnut__face_5":((264,321),),"horse_IronGrey__face_5":((391,365),(394,356)),
    "shield_12__face_3":((428,309),)}
need=shared.need


def compare_fields(np,left,right):
    """Full-array bits; bounded chunks for numeric summaries, no corrected fields."""
    result={}
    for key,a,b in zip(("rgba","aid","weight","team"),left,right):
        need(a.dtype==b.dtype==np.float32 and a.shape==b.shape,"Same-render field extent/type differs")
        av,bv=a.reshape(-1),b.reshape(-1);bits=values=0;maximum=0.
        for offset in range(0,av.size,65536):
            x,y=av[offset:offset+65536],bv[offset:offset+65536]
            bits+=int(np.count_nonzero(x.view(np.uint32)!=y.view(np.uint32)))
            values+=int(np.count_nonzero(x!=y))
            maximum=max(maximum,float(np.max(np.abs(x.astype(np.float64)-y.astype(np.float64)))))
        result[key]=dict(elements=int(av.size),bit_changes=bits,numeric_changes=values,maximum_absolute_difference=maximum)
    return result


def point_values(np,fields,x,y):
    rgba=fields.rgba[y,x];aid,weight,team=(np.float32(a[y,x]) for a in fields[1:])
    need(weight>0 and rgba[3]>0,"Known covered diagnostic point lost coverage")
    depth=np.divide(aid,weight);eligible=np.divide(team,weight)
    normalized=np.float32(np.clip(eligible,np.float32(0),np.float32(1))*rgba[3])
    bits=lambda v:f"{int(np.asarray(v,dtype=np.float32).view(np.uint32)):08x}"
    return dict(rgba=[float(v) for v in rgba],aid=float(aid),weight=float(weight),team_aov=float(team),
        aid_bits=bits(aid),weight_bits=bits(weight),team_aov_bits=bits(team),depth_float32=float(depth),depth_bits=bits(depth),
        current_depth_mm=int(np.rint(np.float64(depth)*1000).clip(0,65534)),
        normalized_team_float32=float(normalized),normalized_team_bits=bits(normalized),
        normalized_team_half_bits=f"{int(np.asarray(normalized,dtype=np.float16).view(np.uint16)):04x}")


class PairedTransport(shared.SingleFilm):
    def __init__(self,*args,sample,**kwargs):
        self.sample,self.films,self.active,self.sinks=sample,[],None,[]
        kwargs.update(scope=SCOPE,sink_type=self.make_sink)
        super().__init__(*args,**kwargs)
        self.result.update(schema="cat-paired-transport-control/1",diagnostic_compositor=True,films=self.films,
            complete_color_phase=False,complete_phase=False,complete_bank=False,quality_equivalence_verified=False,
            stock_whole_CLYs_encoded=False,known_point_codes_only=True,raw_full_films_saved=False)

    def plan(self):
        super().plan()
        need(self.result["original_plan_sha256"]==PLAN_SHA,"Literal original24-film layout required")
        self.result["estimated_peak_output_bytes"]+=max(self.plans[i].pixels for i in SCOPE.indices)*28+4*2**20
        need(self.result["estimated_peak_output_bytes"]<SCOPE.output_budget,"Paired stock-file output forecast exceeds96MiB")
        self.result["maximum_paired_numpy_bytes_forecast"]=max(self.plans[i].pixels for i in SCOPE.indices)*72
        self.result["memory_forecast_scope"]="Direct28B/px plus existing stock-reader44B/px transient; excludes Blender/compositor/cache/allocator. Unqualified under unchanged Job/resident caps."

    def make_sink(self,out,pairs,np,quantize):
        need(len(pairs)==64 and len(set(pairs))==64,"Exact original64 selected pairs required")
        owner=self
        for repeat in range(2):
            sink=PacketSink(out,tuple(dict.fromkeys(case for case,_ in pairs)),96,"direct_repeat"+str(repeat),
                np,quantize,controls=False,mode="pbr2x")
            sink.expected=set(pairs);self.sinks.append(sink)
        class Sink:
            def __call__(self,*args):
                need(owner.active is not None,"Packet outside paired film")
                owner.sinks[owner.active["repeat"]](*args);owner.active["packets"]+=1
            def finish(self):return [dict(row,repeat=i) for i,s in enumerate(owner.sinks) for row in s.finish()]
        return Sink()

    def stream(self,consume):
        runs=[super(PairedTransport,self).stream(consume) for _ in range(2)]
        return dict(views=sum(r["views"] for r in runs),batches=[b for r in runs for b in r["batches"]],repeats=runs)

    def current_memory(self):
        value=self.sample()
        need(value["job_limit_bytes"]==MAX_JOB_BYTES,"Actual paired Job differs")
        return {k:value[k] for k in ("private_bytes","working_set_bytes","job_peak_commit_bytes","job_limit_bytes")}

    def field_files(self):return sorted(Path(self.cap.scratch).glob("current_*.exr"))

    def on_stage(self,name,metadata):
        if name=="before_pool":
            need(self.active is None and len(self.films)<4,"Four sequential paired jobs only")
            ordinal=len(self.films);index=SCOPE.indices[ordinal%2]
            self.active=dict(ordinal=ordinal,index=index,repeat=ordinal//2,state="STAGING",packets=0,
                memory_before_staging=self.current_memory(),plan=self.plan_rows[index])
            self.films.append(self.active)
        if self.active is None:return
        if name=="pre_render":
            need(not self.field_files(),"Retain unexpected/stale stock fields; refuse before render")
            self.active.update(state="RENDERING",log_nonce=str(os.getpid())+"-"+str(time.perf_counter_ns()))
            print("CAT_CATALOGUE_FILM_BEGIN "+self.active["log_nonce"],file=sys.stderr,flush=True)
        if name=="post_render":
            row=self.active;job=deepcopy(self.backend.record["last_job"])
            print("CAT_CATALOGUE_FILM_END "+row["log_nonce"],file=sys.stderr,flush=True)
            need(job["sequence"]==row["ordinal"]+1 and job["render_calls"]==job["finish_calls"]==1
                and job["errors"]==[] and job.get("diagnostic_compositor") is True,"Actual diagnostic native job receipt required")
            row.update(state="RENDERED",native_job=job,memory_after_render=self.current_memory())
        if name=="after_pool_release":
            need(self.active["state"]=="OBSERVED" and self.active["packets"]==len(self.plans[self.active["index"]].placements)
                and not self.field_files(),"Paired field/packet cleanup incomplete before next film")
            self.active.update(state="COMPLETE",memory_after_release=self.current_memory());self.active=None

    def observe(self,index,plan,boxes,direct):
        self.guard_plan(index,plan,boxes)
        row=self.active;need(row is not None and row["index"]==index and row["state"]=="RENDERED","Paired raw film order differs")
        began=time.perf_counter();row["direct_fields"]=field_receipt(self.np,plan,direct)
        paths={name:self.cap._owned_field(name) for name in ("rgba","zaid","weight","team")}
        need(len(set(paths.values()))==4 and set(self.field_files())==set(paths.values()),"Exactly four actual same-render stock files required")
        proofs={}
        for name,path in paths.items():
            need(path.resolve().parent==Path(self.cap.scratch).resolve() and not path.is_symlink()
                and 0<path.stat().st_size<=plan.pixels*(16 if name=="rgba" else 4)+2**20,"Bounded owned stock EXR required")
            with path.open("rb") as stream:need(stream.read(4)==b"\x76\x2f\x31\x01","Actual OpenEXR header required")
            proofs[name]=dict(file=str(path),bytes=path.stat().st_size,sha256=shared.file_sha(path))
        row["stock_files_before_read"]=proofs
        stock=self.cap.reader.read_native(paths,(plan.width,plan.height))  # Qualified image lifetime + successful file unlink.
        for array in stock:array.flags.writeable=False
        need(not any(path.exists() for path in paths.values()),"Successful stock reads must retire exactly owned files")
        row["stock_fields"]=field_receipt(self.np,plan,stock)
        row["same_render_differences"]=compare_fields(self.np,direct,stock)
        row["same_render_bit_identical"]=all(v["bit_changes"]==0 for v in row["same_render_differences"].values())
        points=[]
        placements={entry:(x,y) for entry,x,y in plan.placements}
        for entry,coordinates in POINTS.items():
            if entry not in placements:continue
            px,py=placements[entry];left,top,_,_=boxes[entry]
            for x,y in coordinates:
                fx,fy=px+x-left,py+y-top
                need(0<=fx<plan.width and 0<=fy<plan.height,"Known point outside original film")
                points.append(dict(entry=entry,global_highres=[x,y],packed=[fx,fy],
                    direct=point_values(self.np,direct,fx,fy),stock=point_values(self.np,stock,fx,fy)))
        row.update(known_points=points,state="OBSERVED",stock_cleanup=dict(complete=True,successful_owned_files_unlinked=4),
            observer_seconds=time.perf_counter()-began)
        del stock;self.check()

    def run(self):
        result=super().run();result["render_calls"]=getattr(self.backend,"calls",0)
        result["started_render_boundaries"]=self.started_renders
        result["packets"]=[dict(row,repeat=i) for i,s in enumerate(self.sinks) for row in s.rows]
        if result["complete"]:
            try:
                need(self.active is None and len(self.films)==4 and all(r["state"]=="COMPLETE" for r in self.films),"All four paired film ACKs required")
                repeats=[]
                for index in SCOPE.indices:
                    a,b=[r for r in self.films if r["index"]==index]
                    repeats.append(dict(index=index,direct_field_hashes_equal=a["direct_fields"]==b["direct_fields"],
                        stock_field_hashes_equal=a["stock_fields"]==b["stock_fields"],
                        known_point_values_equal=a["known_points"]==b["known_points"]))
                result["repeatability"]=repeats
                result["same_render_all_bit_identical"]=all(r["same_render_bit_identical"] for r in self.films)
            except BaseException as error:result["errors"].append(repr(error));result["complete"]=False
        result["experiment_complete"]=result["complete"]
        result["limits"]="Diagnostic completion only; same-render raw transport and repeated field hashes/known points. No stock whole-CLY/composition/fullphase/bank/quality/source acceptance."
        return result


def run_control(bpy,np,out,scratch,stage,role,sample,*,check=lambda:None,postprocess_capability=None):
    from pool_readback import DirectPoolReadback
    options=dict(diagnostic_compositor=True)
    if postprocess_capability is not None:options["postprocess_capability"]=postprocess_capability
    def backend(*args):return DirectPoolReadback(*args,**options)
    def experiment(*args,**kwargs):
        kwargs["backend_factory"]=backend
        return PairedTransport(*args,sample=sample,**kwargs)
    return shared.run_slice(bpy,np,out,scratch,stage,role,check=check,experiment_factory=experiment)


def parse_logs(raw,device_id,films):
    need(type(raw) is bytes and 0<len(raw)<=shared.MAX_LOG_BYTES and len(films)==4,"Bounded four-job native log required")
    text=raw.decode("utf8",errors="replace");lines=text.splitlines()
    pattern=r"^Path tracing on: ([^\r\n]+)\r?$|^Rendered (\d+) samples in ([0-9.eE+-]+) seconds\s*$"
    expected=shared.GPU_NAME+" (OptiX) ["+device_id+"]";rows=[];last=-1
    need("All OptiX knobs on default." in text and "Buffer allocate: __sbt," in text,"Phase-wide actual OptiX pipeline proof required")
    for ordinal,row in enumerate(films):
        nonce=row["log_nonce"];need(re.fullmatch(r"[0-9]+-[0-9]+",nonce) is not None,"Exact nonce required")
        begin,end="CAT_CATALOGUE_FILM_BEGIN "+nonce,"CAT_CATALOGUE_FILM_END "+nonce
        need(lines.count(begin)==lines.count(end)==1,"Unique sampling scope required")
        a,b=lines.index(begin),lines.index(end);need(last<a<b,"Ordered nonoverlapping jobs required");last=b
        events=re.findall(pattern,"\n".join(lines[a+1:b]),re.MULTILINE)
        need(len(events)==2 and events[0]==(expected,"","") and events[1][0]=="" and events[1][1]=="64","One actual OptiX64-sample job per paired film")
        seconds=float(events[1][2]);need(math.isfinite(seconds) and 0<seconds<=MAX_SECONDS,"Finite sampling time required")
        rows.append(dict(ordinal=ordinal,index=row["index"],repeat=row["repeat"],samples=64,sampling_seconds=seconds))
    need(len(re.findall(pattern,text,re.MULTILINE))==8,"Exactly four native jobs required")
    return dict(verified=True,render_calls=4,samples_per_job=64,jobs=rows,log_bytes=len(raw),log_sha256=hashlib.sha256(raw).hexdigest())


def authorize():
    import resource_safety as safety
    hold=safety.require_released_hold()
    safety.load_work_envelope(hold).validate_pilot(Path(__file__).relative_to(ROOT).as_posix(),shared.file_sha(__file__),
        budget=MAX_JOB_BYTES,resident=RESIDENT_BYTES,timeout=MAX_SECONDS,blender_threads=2,cycles_allocation_log=True)
    return hold


def early_postprocess(bpy,cycles):
    """Cheap qualified stock identity first; no scene/renderer construction."""
    from cycles_readback import diagnostic_postprocess_proof,official_signature
    signature=official_signature(bpy,cycles)
    return dict(stock_signature=signature,public_flag=diagnostic_postprocess_proof(cycles))


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ("start-token","out","scratch"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None);authorize()
    split=sys.argv.index("--")
    need(sys.argv[1:split]==["--background","--factory-startup","-t","2","--python-exit-code","1","--debug-cycles","--verbose","3","--python",str(Path(__file__).resolve())],"Exact factory CPU2/allocation-log3 command required")
    from hybrid_batch_probe import pin_sources,source_paths,current_memory_sampler,StageLog
    from assembly_probe import await_budget
    from catalogue_thread_role import Cpu1ToGpu2Role
    helpers=[HERE/name for name in ("catalogue_transport_control.py","catalogue_film_scope.py","catalogue_slice_probe.py","output_census.py",
        "catalogue_gpu_probe.py","catalogue_snapshot.py","catalogue_pool.py","catalogue_thread_role.py","frozen_catalogue.py",
        "frozen_pose.py","frozen_shader_fields.py","pool_readback.py","cycles_readback.py","cycles_callback_probe.py",
        "shield_frozen_render.py","gpu_safety_probe.py","resource_safety.py","work_envelope.py","postprocess_capability.py")]
    budget=await_budget(args.start_token)
    need(budget==MAX_JOB_BYTES,"Exact paired5.25GiB Job required")
    pins=pin_sources(args.source_ref,paths=source_paths()+helpers)
    role=Cpu1ToGpu2Role.from_start_token(args.start_token)
    from shield_frozen_render import validate_output,DeviceScope
    from gpu_safety_probe import allocation_unit
    out,scratch=validate_output(args.out,args.scratch)
    need(all(not p.is_relative_to(shared.INPUT) and not shared.INPUT.is_relative_to(p) for p in (out,scratch)),"Protected input/output overlap")
    unit=allocation_unit(out);need(unit<=4096,"Paired output forecast requires <=4KiB clusters")
    for path in (out,scratch):path.mkdir(parents=True,exist_ok=True)
    import bpy
    import numpy as np
    import cycles
    need(bpy.app.background and bpy.app.version==(4,4,0) and bpy.app.build_hash==b"05377985c527","Pinned background Blender required")
    result=dict(schema="cat-paired-transport-control/1",complete=False,experiment_complete=False,errors=[],cleanup_errors=[],
        complete_phase=False,complete_color_phase=False,complete_bank=False,quality_equivalence_verified=False,source_ref=args.source_ref,source_files=pins)
    try:
        proof=early_postprocess(bpy,cycles);result["early_postprocess_proof"]=proof
        from postprocess_capability import load_postprocess_capability
        from cycles_readback import diagnostic_postprocess_proof
        capability=load_postprocess_capability(authorize(),proof["stock_signature"])
        proof["postprocess_capability"]=capability.record()
        proof["public_flag"]=diagnostic_postprocess_proof(cycles,postprocess_capability=capability)
        need(proof["public_flag"].get("qualified"),"Exact public stock postprocess bool True unavailable")
    except BaseException as error:
        result["errors"].append("EARLY REFUSED before heavy input/GPU: "+repr(error))
        shared.publish(out/"PAIRED_TRANSPORT_CONTROL.json",result)
        raise RuntimeError(result["errors"][-1])
    sample,startup=current_memory_sampler();need(sample()["job_limit_bytes"]==budget,"Actual paired Job differs")
    stage=StageLog(out/"stages.jsonl",sample,max_rows=256);devices=DeviceScope(bpy,tiny=False);began=time.perf_counter()
    def check():
        need(time.perf_counter()-began<=MAX_SECONDS,"Finite paired deadline reached")
        shared.check_output(out,scratch,unit,scope=SCOPE)
    try:
        selection=devices.apply();active=[d for d in selection["devices"] if d["use"]]
        need(len(active)==1 and active[0]["type"]=="OPTIX" and active[0]["name"]==shared.GPU_NAME,"Exactly one qualified OptiX device required")
        result=run_control(bpy,np,out,scratch,stage,role,sample,check=check,postprocess_capability=capability)
        result["early_postprocess_proof"]=proof;result["gpu_selection"]=selection
        if result["complete"]:
            with (out.parent/"stderr.log").open("rb") as stream:raw=stream.read(shared.MAX_LOG_BYTES+1)
            result["native_sampling"]=parse_logs(raw,active[0]["id"],result["films"])
    except BaseException as error:result["errors"].append(repr(error));result["complete"]=False
    finally:
        try:result["device_cleanup"]=devices.close()
        except BaseException as error:result["cleanup_errors"].append("device: "+repr(error))
        try:
            loaded=[Path(m.__file__).resolve() for m in tuple(sys.modules.values()) if isinstance(getattr(m,"__file__",None),str)
                and Path(m.__file__).resolve().is_relative_to(ROOT) and Path(m.__file__).suffix==".py"]
            pins.update(pin_sources(args.source_ref,paths=loaded))
            need(pin_sources(args.source_ref,paths=[ROOT/name for name in pins])==pins,"Executed paired source bookend changed")
            result["output_allocated_bytes"]=shared.check_output(out,scratch,unit,scope=SCOPE)
        except BaseException as error:result["errors"].append("source/output bookend: "+repr(error))
        result.update(source_ref=args.source_ref,source_files=pins,hard_job_bytes=budget,resident_estimate_bytes=RESIDENT_BYTES,
            memory_startup=startup,stage_memory=stage.summary())
        result["complete"]=bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
        result["experiment_complete"]=result["complete"]
        need(len(json.dumps(result,allow_nan=False).encode())<=shared.REPORT_RESERVE,"Paired receipt exceeds2MiB reservation")
        stage.close();shared.publish(out/"PAIRED_TRANSPORT_CONTROL.json",result)
    need(result["complete"],"Paired transport diagnostic incomplete; preserve evidence")


if __name__=="__main__":main()
