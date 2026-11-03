"""Finite asset-free persistent-engine/direct-pass API qualification.

Three separate CPU jobs; no callback loop, exporter, GPU, installation or
quality/45-minute claim. Stock Combined uses transient32-bitRGBAEXR only;
native scalar AOVs have separately labeled analytic/repeat checks.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))  # Also works via cold runpy from repository CWD.

from cycles_callback_probe import (Fixture,STATES,PASSES,KINDS,need,save,differences,
    main_ids,source_state,context_state,pointer,factory_render_results)
from cycles_readback import CyclesReadback,ADDON_SHA,ADDON,official_signature

FILMS=((32,24),(24,32),(32,24))
RENAMES=dict(zip(PASSES[1:],("CAT_NATIVE_Z","CAT_NATIVE_TEAM","CAT_NATIVE_WEIGHT")))


def pin_sources(ref,extra_sources=()):
    need(len(ref)==40 and all(c in "0123456789abcdef" for c in ref),"Committed full source reference required")
    rows={}
    extras=tuple(Path(p).resolve() for p in extra_sources)
    need(len(extras)<=4 and all(p.is_relative_to(ROOT) and p.suffix==".py" for p in extras),"At most4 explicit repository Python helpers required")
    for path in (Path(__file__).resolve(),HERE/"cycles_readback.py",HERE/"cycles_callback_probe.py",HERE/"buffers.py",
                 HERE/"assembly_probe.py",HERE/"material_probe.py",HERE.parent/"cataphract-export-speed-20261029/system_probe.py",*extras):
        relative=path.relative_to(ROOT).as_posix();raw=path.read_bytes()
        original=subprocess.check_output(["git","-C",str(ROOT),"show",ref+":"+relative],
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),timeout=20)
        need(raw.replace(b"\r\n",b"\n")==original,"Uncommitted readback dependency: "+relative)
        rows[relative]=hashlib.sha256(raw).hexdigest()
    for name,digest in ADDON_SHA.items():need(hashlib.sha256((ADDON/name).read_bytes()).hexdigest()==digest,"Official addon changed")
    return rows


def fields_dict(fields):
    return {"Combined":fields.rgba,"CAT_API_Z":fields.aid[:,:,None],
            "CAT_API_TEAM":fields.team[:,:,None],"CAT_API_WEIGHT":fields.weight[:,:,None]}


def compare_state(candidate,stock,state,np):
    from cycles_callback_probe import check_fields
    proof=check_fields(candidate,state,np)
    compared=differences({"Combined":candidate["Combined"]},{"Combined":stock},np)
    need(compared["Combined"]["max_abs"]<=1e-5,"Direct Combined differs from untouched stock beyond1e-5")
    alpha=candidate["Combined"][:,:,3]
    asymmetry=float(np.max(np.abs(alpha-alpha[::-1])))
    need(asymmetry>.1,"Asymmetric fixture did not distinguish vertical pass orientation")
    return dict(actual_stock_combined=compared,analytic_scalars=proof,
        vertical_flip_alpha_difference=asymmetry,scalar_stock_reference_read=False,
        reference_scope="All Combined pixels stock; scalar values opaque analytic plane interior only")


def qualify_reuse(stats,records):
    need(len(records)==3 and [tuple(r["extent"]) for r in records]==list(FILMS),"All three actual variable films required")
    need(stats["created_outer_sessions"]==1 and stats["freed_outer_sessions"]==0,
         "Expected one persistent outer session before scope close")
    need(stats["native_renders"]==stats["official_finishes"]==stats["official_updates"]==3,
         "Exactly three separate official jobs required")
    need(len(stats["live_outer_session_handles"])==1 and not stats["cleanup_errors"],"Expected one live outer session")
    for name in ("engine_pointer","constructor_generation","outer_session_handle"):
        need(len({r[name] for r in records})==1 and records[0][name]!=0,"Actual engine/outer handle changed: "+name)
    generations=sorted({r["constructor_generation"] for r in records});total=stats["constructors"]
    need(type(total) is int and total>0 and all(type(g) is int and 0<g<=total for g in generations),
         "Rendered generation exceeds actual constructor inventory")
    need(records[0]["outer_session_handle"]==stats["live_outer_session_handles"][0],"Live session bookkeeping differs")
    return dict(one_rendered_engine_instance_observed=True,one_outer_session_handle_observed=True,
        total_initializer_calls=total,rendered_initializer_generations=generations,
        initializer_generations_without_render_receipts=total-len(generations),initializer_call_cause_observed=False,
        inner_session_reuse_directly_observed=False,hardware_blas_reuse_proven=False,
        scope="One actual rendered engine pointer/initializer generation and outer BlenderSession across three separate jobs. Counter constructors counts __init__ invocations, not distinct engine instances. Other initializer generations have no render receipts; their causes and internal Cycles Session/BLAS are not observed")


class ReadbackFixture(Fixture):
    def __init__(self,*args):
        super().__init__(*args,separate_jobs_only=True)
        self.manager=None
        self.result.update(mode="persistent-separate-jobs",fixed=dict(films=[list(f) for f in FILMS],
            samples=64,device="CPU",threads=2,states=list(STATES),roi="Full uncropped asymmetric film"),
            references=dict(stock_combined=[]),candidate=[],loop_tested=False,
            support_scope="Persistent official-Cycles delegate; direct four-pass transport across separate jobs")

    def build(self):
        super().build()
        for aov in self.scene.view_layers[0].aovs:aov.name=RENAMES[aov.name]
        for node in self.material.node_tree.nodes:
            if node.type=="OUTPUT_AOV":node.aov_name=RENAMES[node.aov_name]
            if node.type=="OUTPUT_MATERIAL":node.target="CYCLES"
        mesh=self.owned["meshes"][0]
        mesh.vertices[2].co=(.65,.7,0);mesh.vertices[3].co=(-1,.4,0);mesh.update()
        self.result["synthetic_fixture"]=dict(asymmetric_quad=True,material_output_target="CYCLES",
            native_aov_names=list(RENAMES.values()),stock_scalar_aov_read=False)

    def stock_combined_variable(self,index):
        """Public image reader, owned transient reference transport only."""
        from buffers import NativeFieldReader
        path=self.out/("stock_transport_"+str(index)+".exr")
        need(not path.exists(),"Preserve existing stock reference EXR")
        r=self.scene.render;r.filepath=str(path);r.image_settings.file_format="OPEN_EXR"
        r.image_settings.color_mode="RGBA";r.image_settings.color_depth="32"
        self.render_job("CYCLES",write_still=True)
        need(path.is_file() and 0<path.stat().st_size<=1024*1024,"Bounded stock EXR missing")
        raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
        before={x.as_pointer() for x in self.bpy.data.images}
        value=NativeFieldReader(lambda:self.bpy.data.images,max_pixels=32*32,unlink=True).read_rgba(path,FILMS[index])
        need(not path.exists() and {x.as_pointer() for x in self.bpy.data.images}==before,"Stock reference transport not removed")
        need(self.np.isfinite(value).all(),"Nonfinite stock reference")
        return value,dict(bytes=len(raw),sha256=digest,temporary_exr_removed=True,file_image_removed=True,
            orientation="top-down",transport="Untouched stock CYCLES temporary32-bitRGBAEXR -> public FILE bulk reader")

    def stage_readback(self,name,**details):
        self.result["last_manager_stage"]=dict(name=name,**details);self.at(name)

    def input_state(self,state):
        color=list(self.material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value)
        energy=float(self.lights[0].data.energy);z=float(self.camera.location.z)
        expected=(.8,.12,.04,1) if state=="A" else (.04,.2,.8,1)
        need(max(abs(a-b) for a,b in zip(color,expected))<1e-6 and energy==(100 if state=="A" else 55)
            and z==(3 if state=="A" else 4),"Actual synthetic material/light/camera state differs")
        return dict(base_color=color,key_energy=energy,camera_z=z)

    def pre_close_guard(self):
        """Qualify source/Main/owners BEFORE global persistent-engine release."""
        b=self.bpy;now=main_ids(b.data)
        owned={k:{pointer(x) for x in a} for k,a in self.owned.items()}
        transients=[x for p,x in now["images"].items() if p not in self.before["images"] and p not in owned["images"]]
        need(all(x.type=="RENDER_RESULT" and x.name=="Render Result" and x.users in (0,1)
            and not x.use_fake_user and x.library is None for x in transients),"Unknown native image before engine cleanup")
        transient_ids={pointer(x) for x in transients}
        need(all(set(now[k])==set(self.before[k])|owned[k]|(transient_ids if k=="images" else set()) for k in KINDS),
             "Unknown Main IDs before engine cleanup")
        need(source_state({k:{p:now[k][p] for p in self.before[k]} for k in KINDS})==self.protected,
             "Protected source changed before engine cleanup")
        need(context_state(b)==self.context,"Original context changed before engine cleanup")
        allowed=set().union(*owned.values())|{pointer(s.collection) for s in self.owned["scenes"]}
        users=b.data.user_map(subset={x for a in self.owned.values() for x in a}|set(transients))
        need(all(pointer(user) in allowed for values in users.values() for user in values),"Foreign users before engine cleanup")
        extra=self.qualified_scene_extra(now,users)
        need(all(not x.use_fake_user and (x.users==len(users.get(x,set())) or x is extra)
            for a in self.owned.values() for x in a),"Unqualified owned users before engine cleanup")
        need(all(not users.get(x) for x in transients),"Native result has Main owners before engine cleanup")
        # Factory native RenderResult is allowed to acquire renderer payload,
        # never a new identity/type/users/source/fake/library contract.
        current=factory_render_results(b.data);keys=("pointer","name","type","source","users","fake","library")
        before=[tuple(x[k] for k in keys) for x in self.result["factory_render_result_before"]]
        after=[tuple(x[k] for k in keys) for x in current if x["pointer"] in self.before["images"]]
        need(before==after,"Factory native result metadata changed before engine cleanup")
        self.result["pre_close_guard"]=dict(complete=True,protected_main_source_context_exact=True,
            incoming_owners_qualified=True,before_global_engine_release=True)
        self.at("manager.pre_close_qualified")

    def run(self):
        self.build()
        for index,state in enumerate(STATES):
            self.scene.render.resolution_x,self.scene.render.resolution_y=FILMS[index]
            self.apply(state);self.at("stock.before_job."+str(index))
            rgba,transport=self.stock_combined_variable(index)
            self.result["references"]["stock_combined"].append(dict(state=state,extent=list(FILMS[index]),
                inputs=self.input_state(state),fields=self.archive("stock_"+str(index),{"Combined":rgba}),transport=transport))
        self.manager=CyclesReadback(self.bpy,self.np,self.cycles,self.scene,self.scene.view_layers[0],
            max_pixels=32*32,stage=self.stage_readback,pre_close=self.pre_close_guard)
        records=[];self.result["comparisons"]=[]
        with self.manager:
            for index,state in enumerate(STATES):
                self.scene.render.resolution_x,self.scene.render.resolution_y=FILMS[index]
                self.apply(state);self.at("candidate.before_job."+str(index))
                fields,receipt=self.manager.render();values=fields_dict(fields)
                self.result["candidate"].append(dict(state=state,receipt=receipt,fields=self.archive("direct_"+str(index),values)))
                self.result["candidate"][-1]["inputs"]=self.input_state(state)
                records.append(receipt)
                self.result["comparisons"].append(compare_state(values,self.arrays["stock_"+str(index)]["Combined"],state,self.np))
                self.at("candidate.after_checks."+str(index))
            stats=self.manager.stats();self.result["manager_before_close"]=stats
            self.result["persistent_reuse"]=qualify_reuse(stats,records)
            repeat=differences(self.arrays["direct_0"],self.arrays["direct_2"],self.np)
            need(all(v["max_abs"]<=1e-5 for v in repeat.values()),"Persistent A repeat changed")
            self.result["repeat"]=repeat
        self.result["manager_close"]=self.manager.close()
        after=self.manager.stats();need(after["freed_outer_sessions"]==1 and not after["live_outer_session_handles"],"Persistent session did not close")
        self.result.update(api_supported=True,manager_after_close=after)

    def close(self):
        if self.manager is not None:self.result["manager_close"]=self.manager.close()
        super().close()


def main(*,fixture_factory=None,extra_sources=()):
    need(fixture_factory is None or callable(fixture_factory),"Explicit optional fixture factory must be callable")
    parser=argparse.ArgumentParser()
    for name in ("out","start-token"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sources=pin_sources(args.source_ref,extra_sources)
    import assembly_probe
    budget=assembly_probe.await_budget(args.start_token);need(0<budget<=2*2**30,"Readback fixture requires <=2GiB hard Job")
    out=args.out.resolve();root=(ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out!=root and out.is_relative_to(root),"Owned numeric output required");out.mkdir(parents=True,exist_ok=True)
    need(not any(out.iterdir()),"Preserve existing evidence; choose empty numeric output")
    import bpy
    import numpy as np
    import cycles
    official_signature(bpy,cycles)
    fixture=(fixture_factory or ReadbackFixture)(bpy,np,cycles,out)
    try:fixture.run()
    except BaseException as error:fixture.result["errors"].append(dict(stage=fixture.result["stage"],error=repr(error)))
    finally:
        try:fixture.close()
        except BaseException as error:fixture.result["cleanup_errors"].append(repr(error))
    try:need(pin_sources(args.source_ref,extra_sources)==sources,"Readback source/addon bookend changed")
    except BaseException as error:fixture.result["errors"].append(dict(stage="source_bookend",error=repr(error)))
    result=fixture.result;result.update(source_ref=args.source_ref,source_files=sources,addon_sha256=ADDON_SHA,hard_job_bytes=budget,
        complete=bool(result["api_supported"] and result.get("cleanup",{}).get("complete") and not result["errors"] and not result["cleanup_errors"]))
    save(out/"API_PROBE.json",result)
    if not result["complete"]:raise RuntimeError("Persistent readback API fixture failed; API_PROBE.json preserved")
    save(out/"NATIVE_COMPLETE.json",dict(source_ref=args.source_ref,api_probe_sha256=hashlib.sha256((out/"API_PROBE.json").read_bytes()).hexdigest(),
        api_supported=True,mode=result["mode"],loop_tested=False,quality_equivalence_verified=False,complete_bank=False,installed=False))


if __name__=="__main__":main()
