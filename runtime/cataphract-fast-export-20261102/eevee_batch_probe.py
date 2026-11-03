"""Finite, unpromoted same-film Cycles/EEVEE experiment; numeric evidence only.

Original pool staging supplies the camera, geometry, shared meshes, lights and
native AOVs once. Subsequent renders leave that scene unchanged. EEVEE scalar
AOVs are internally half precision in installed Blender4.4.0; EXR32 does not
repair that. Built-in Depth is an independent diagnostic, never a replacement.
No Blender/NumPy/asset import precedes committed inputs and the hard START gate.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = ("core_scale_steel", "core_scale_fire_gilded")
FACES = (0, 4)
MAX_JOB_BYTES = 21*2**28  # 5.25GiB, whole owned Job.
SEQUENCE = (("cycles_first", "CYCLES"), ("cycles_repeat", "CYCLES"),
    ("eevee_cold", "BLENDER_EEVEE_NEXT"), ("eevee_hot1", "BLENDER_EEVEE_NEXT"),
    ("eevee_hot2", "BLENDER_EEVEE_NEXT"), ("eevee_hot3", "BLENDER_EEVEE_NEXT"),
    ("cycles_bookend", "CYCLES"))
EEVEE_ONLY = tuple(row for row in SEQUENCE if row[1]=="BLENDER_EEVEE_NEXT")


class _StagedWithoutRender(Exception):
    """Private stop at the original pool's pre-render callback boundary."""


def stage_without_render(cap, invoke, on_staged):
    """Run original placement/guards, stopping before render/read/encoding.

    The actual pinned pool method does not catch this private signal. A normal
    return is rejected, as is a different instance of the exception. Reader and
    stage callback are restored even when staging or its observation fails.
    """
    previous_reader,previous_stage=cap.reader,cap.stage
    signal=_StagedWithoutRender()
    def stop(name,**metadata):
        if name=="pre_render":
            previous_stage(name,render_suppressed=True,**metadata)
            on_staged()
            raise signal
        previous_stage(name,**metadata)
    try:
        cap.stage=stop
        try: invoke()
        except _StagedWithoutRender as stopped:
            if stopped is not signal: raise
        else: raise RuntimeError("Native staging did not stop at its pre-render boundary")
    finally:
        cap.reader,cap.stage=previous_reader,previous_stage


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def validate_budget(value):
    if type(value) is not int or not 0<value<=MAX_JOB_BYTES:
        raise RuntimeError("At most5.25GiB hard Job required")
    return value


def publish(out, result):
    path = Path(out)/"COMPARISON.json"
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    pending.replace(path)


def compare_fields(candidate, reference, np):
    if (tuple(candidate["origin"]) != tuple(reference["origin"])
            or candidate["rgba"].shape != reference["rgba"].shape):
        raise ValueError("Matched scene changed native crop layout")
    a, b = candidate["rgba"], reference["rgba"]
    paired = (a[:,:,3] > 0) & (b[:,:,3] > 0)
    result = dict(pixels=int(a.shape[0]*a.shape[1]), occupied=int((a[:,:,3]>0).sum()),
        occupancy_changes=int(np.count_nonzero((a[:,:,3]>0)!=(b[:,:,3]>0))))
    for name, left, right in (("rgb",a[:,:,:3],b[:,:,:3]), ("alpha",a[:,:,3],b[:,:,3]),
            ("team",candidate["team"],reference["team"]),
            ("aid",candidate["aid"],reference["aid"]),
            ("weight",candidate["weight"],reference["weight"]),
            ("team_aov",candidate["team_aov"],reference["team_aov"])):
        finite = np.isfinite(left) & np.isfinite(right)
        result[name] = dict(float32_bit_changes=int(np.count_nonzero(left.view(np.uint32)!=right.view(np.uint32))),
            half_bit_changes=int(np.count_nonzero(left.astype(np.float16).view(np.uint16)!=right.astype(np.float16).view(np.uint16))),
            nonfinite_values=int(np.count_nonzero(~finite)),
            maximum_absolute=float(np.max(np.abs(left[finite].astype(np.float64)-right[finite]))) if finite.any() else None)
    valid = paired & np.isfinite(candidate["depth"]) & np.isfinite(reference["depth"])
    z, rz = candidate["depth"][valid], reference["depth"][valid]
    result["depth"] = dict(paired_covered=int(paired.sum()),
        finite_pairs=int(valid.sum()), invalid_covered=int(np.count_nonzero(paired & ~valid)),
        maximum_absolute_m=float(np.max(np.abs(z.astype(np.float64)-rz))) if z.size else None,
        corrected_mm_changes=int(np.count_nonzero(np.rint(z.astype(np.float64)*1000)
            != np.rint(rz.astype(np.float64)*1000))))
    raw, old_raw = candidate["raw_depth"][paired], reference["raw_depth"][paired]
    finite = np.isfinite(raw) & np.isfinite(old_raw)
    result["independent_raw_depth"] = dict(finite_pairs=int(finite.sum()),
        maximum_absolute_m=float(np.max(np.abs(raw[finite].astype(np.float64)-old_raw[finite]))) if finite.any() else None,
        semantics="Built-in nearest-sample Depth; not sampled native camera-Z/WEIGHT")
    result["quality_equivalence_verified"] = False
    return result


class EeveeBatchExperiment:
    """Engine orchestration with an explicit adapter, independently fake-testable."""
    def __init__(self, adapter, configure, out, stage, *, sequence="matched"):
        if sequence not in ("matched","eevee-only"): raise ValueError("Explicit supported engine sequence required")
        self.adapter, self.configure, self.out, self.stage = adapter, configure, Path(out), stage
        self.sequence=sequence

    def run(self):
        adapter, scene = self.adapter, self.adapter.scene
        original_engine = scene.render.engine
        original_samples = getattr(scene.eevee, "taa_render_samples", None)
        result = dict(complete=False, passes=[], errors=[], restoration_errors=[],
            quality_equivalence_verified=False, promoted=False, complete_bank=False,
            scalar_aov_precision="EEVEE R16F sample and accumulation; unchanged native AOVs",
            gpu_memory_scope="External supervisor/adapter telemetry; not inferred from image sizes",
            sequence=self.sequence,reference_label="eevee_cold" if self.sequence=="eevee-only" else "cycles_first",
            cycles_reference_available=False,renderer_order=[],
            renderer_order_scope="Successful packed operator/field passes; whole controls separately listed",
            preparation_scope="Original prepared-cache HIT, CPU threads2 and constructor device discovery unchanged",
            memory_counter_scope="Whole-Job commit, parent private/working set and external GPU counters are separate")
        reference, signature = None, None
        try:
            if original_engine != "CYCLES":
                raise RuntimeError("Original Cycles scene required")
            selected=EEVEE_ONLY if self.sequence=="eevee-only" else SEQUENCE
            if self.sequence=="eevee-only": adapter.prepare_without_render()
            for index, (label, engine) in enumerate(selected):
                settings = self.configure(scene, engine)
                adapter.update_passes()
                self.stage("before_engine_pass", label=label, engine=engine)
                records, report = adapter.render(first=index==0 and self.sequence=="matched")
                current = adapter.signature()
                if index == 0:
                    signature, reference = current, records
                    result["cycles_reference_available"]=engine=="CYCLES"
                elif current != signature:
                    raise RuntimeError("Fixed scene changed between engine renders")
                row = dict(label=label, engine=engine, settings=settings, report=report,
                    fixed_scene_sha256=current, archive=adapter.archive(label, records),
                    comparisons={} if reference is records else adapter.compare(records, reference))
                result["passes"].append(row)
                result["renderer_order"].append(engine)
                publish(self.out, result)
                self.stage("after_engine_pass", label=label, engine=engine)
                if index: del records
            adapter.finish_packed()
            if self.sequence=="matched":
                result["whole_actor_controls"] = adapter.whole_controls(self.configure)
            else:
                result["whole_actor_controls"]=[]
                result["whole_actor_controls_skipped"]="Explicit eevee-only: no Cycles or whole-actor rendering"
            result["complete"] = True
        except Exception as error:
            result["errors"].append(repr(error))
            (self.out/"FAILED.log").write_text(traceback.format_exc(), encoding="utf-8")
        finally:
            reference = None
            for label, restore in (("engine",lambda:setattr(scene.render,"engine",original_engine)),
                    ("eevee_samples",lambda:setattr(scene.eevee,"taa_render_samples",original_samples)
                        if original_samples is not None else None), ("adapter",adapter.close)):
                try: restore()
                except Exception as error: result["restoration_errors"].append(label+": "+repr(error))
            try: result["source_guard"] = adapter.verify()
            except Exception as error: result["source_guard_error"] = repr(error)
            if result["restoration_errors"] or "source_guard_error" in result: result["complete"] = False
            result["renderer_attempt_order"]=list(getattr(adapter,"renderer_attempts",()))
            result["completed_context_renders"]=sum(row["report"]["entries"] for row in result["passes"])
            publish(self.out, result)
        return result


def scene_signature(cap, shader_signature, *, include_eevee_settings=True):
    """Read back all scene objects, material graphs and native link routing."""
    def pointer(value): return value.as_pointer() if value else 0
    def vector(value): return tuple(float(x) for x in value)
    objects, materials = [], {}
    if len(cap.s.objects) > 4096: raise RuntimeError("Finite scene inventory exceeded")
    for ob in cap.s.objects:
        slots = [(slot.link,pointer(slot.material)) for slot in ob.material_slots]
        for slot in ob.material_slots:
            if slot.material:
                m=slot.material
                materials[pointer(m)] = (shader_signature(m) if m.use_nodes and m.node_tree
                    else digest(dict(color=list(m.diffuse_color),metallic=m.metallic,roughness=m.roughness)))
        row = dict(id=pointer(ob),data=pointer(ob.data),matrix=[vector(v) for v in ob.matrix_world],
            hide_render=ob.hide_render,camera=ob.visible_camera,shadow=ob.visible_shadow,
            pass_index=ob.pass_index,materials=slots)
        if ob.type == "LIGHT":
            data = ob.data
            row["light"] = {key:getattr(data,key) for key in
                ("type","energy","shape","size","size_y","use_shadow","use_custom_distance","cutoff_distance")
                if hasattr(data,key)}
            row["light"]["color"] = vector(data.color)
            row["receiver"] = pointer(ob.light_linking.receiver_collection)
            row["blocker"] = pointer(ob.light_linking.blocker_collection)
        objects.append(row)
    routing = []
    for slot in cap._slots:
        collection = slot["collection"]
        members = list(collection.objects); states = list(collection.collection_objects)
        if len(members)!=len(states) or collection.children or {pointer(o) for o in members}!={pointer(o) for o in slot["objects"]}:
            raise RuntimeError("Native context collection membership changed")
        if any(item.light_linking.link_state!="INCLUDE" for item in states):
            raise RuntimeError("Native context must include every receiver and shadow blocker")
        for light in slot["lights"]:
            if light.light_linking.receiver_collection!=collection or light.light_linking.blocker_collection!=collection:
                raise RuntimeError("Native receiver/blocker routing changed")
        routing.append(dict(collection=pointer(collection), members=[pointer(o) for o in members],
            states=[item.light_linking.link_state for item in states]))
    if len(routing)!=4 or len({row["collection"] for row in routing})!=4:
        raise RuntimeError("Four distinct native contexts required")
    r,cam = cap.s.render,cap.cam.cam
    world=cap.s.world
    world_graph=(shader_signature(SimpleNamespace(node_tree=world.node_tree,
        cycles=SimpleNamespace(emission_sampling="world-tree-signature")))
        if world and world.use_nodes and world.node_tree else None)
    state = dict(objects=objects,materials=materials,routing=routing,
        camera=dict(matrix=[vector(v) for v in cam.matrix_world],ortho=cam.data.ortho_scale,
                    clip_start=cam.data.clip_start,clip_end=cam.data.clip_end,type=cam.data.type),
        render={key:getattr(r,key) for key in ("resolution_x","resolution_y","resolution_percentage",
            "use_border","use_crop_to_border","film_transparent","threads")},
        aovs=[(a.name,a.type) for a in cap.s.view_layers[0].aovs],
        eevee={key:getattr(cap.s.eevee,key) for key in
            ("use_raytracing","use_fast_gi","use_shadows","shadow_ray_count","shadow_step_count")
            if include_eevee_settings and hasattr(cap.s.eevee,key)},
        world=pointer(world),world_color=vector(world.color) if world else None,world_graph=world_graph)
    return digest(state)


class NativeBatchAdapter:
    def __init__(self, cap, bpy, np, out, stage):
        from hybrid_probe import shader_signature
        from native_scale_probe import PixelScale
        self.cap,self.bpy,self.np,self.out,self.stage = cap,bpy,np,Path(out),stage
        self.scene,self.shader_signature,self.camera = cap.s,shader_signature,PixelScale(cap)
        self.layout,self.aux,self.fixed,self.captured = None,None,None,None
        self.original_reader,self.original_stage = cap.reader,cap.stage
        self.plan,self.boxes,self.entries = None,None,None
        self.renderer_attempts=[]

    def update_passes(self): self.bpy.context.view_layer.update_render_passes()

    def signature(self): return scene_signature(self.cap,self.shader_signature)

    def _observe(self, name, **data):
        self.original_stage(name,**data)
        if name == "pre_render":
            current = self.signature()
            if self.fixed is None: self.fixed = current
            elif current!=self.fixed: raise RuntimeError("Fixed scene changed before native render")

    def read_native(self, *args, **kwargs):
        self.captured = self.original_reader.read_native(*args,**kwargs)
        return self.captured

    def _records(self, fields):
        np,cap,plan = self.np,self.cap,self.plan
        raw = self.original_reader.read_scalar(cap._owned_field("raw_depth"),(plan.width,plan.height))
        records = {}
        for entry,px,py in plan.placements:
            left,top,w,h = self.boxes[entry]
            crop = lambda value:value[py:py+h,px:px+w].copy()
            rgba,aid,weight,team_aov = [crop(a) for a in fields]
            alpha = rgba[:,:,3]; active = alpha>0
            if (not np.isfinite(rgba).all() or np.any(alpha[[0,-1],:]>0) or np.any(alpha[:,[0,-1]]>0)):
                raise RuntimeError("Actual finite color exceeds measured native crop")
            depth = np.divide(aid,weight,out=np.full_like(alpha,np.inf),where=weight>0)
            eligible = np.divide(team_aov,weight,out=np.zeros_like(alpha),where=weight>0)
            invalid = (~np.isfinite(depth) | (depth<=0) | (depth>=65.534) | (weight<=0)) & active
            invalid_team = ~np.isfinite(eligible) | (eligible<-.0001) | (eligible>1.001)
            records[entry] = dict(rgba=rgba,depth=depth,team=np.clip(eligible,0,1)*alpha,
                aid=aid,weight=weight,team_aov=team_aov,raw_depth=crop(raw),origin=(left,top),
                invalid_native_coverage=self.np.array([int(invalid.sum()),int(invalid_team.sum())],np.int64))
        return records

    def _prepare(self):
        cap = self.cap
        from view_batch import plan_batches
        cap.restore_single(); self.camera.set(2)
        self.entries = [case+"__face_"+str(face) for case in CASES for face in FACES]
        self.boxes = cap._boxes(self.entries)
        plans = plan_batches(self.boxes,width=1024,max_pixels=2**20,max_entries=4)
        if len(plans)!=1 or len(plans[0].placements)!=4: raise RuntimeError("One four-context film required")
        self.plan = plans[0]
        depth_socket = cap.fields.inputs["z"].links[0].from_socket
        self.aux = cap.s.node_tree.nodes.new("CompositorNodeOutputFile")
        self.aux.base_path = str(cap.scratch)
        self.aux.format.file_format = "OPEN_EXR"; self.aux.format.color_mode = "BW"
        self.aux.format.color_depth = "32"; self.aux.format.exr_codec = "ZIP"
        self.aux.file_slots[0].path = "current_raw_depth_"
        cap.s.node_tree.links.new(depth_socket,self.aux.inputs[0])
        self.layout = cap._field_layout()
        group = [entry for entry,_,_ in self.plan.placements]
        cap._stage_pool(group)
        return group

    def prepare_without_render(self):
        cap=self.cap
        if cap.s.render.engine!="CYCLES": raise RuntimeError("Original engine required for native placement guards")
        group=self._prepare(); before=cap._render_calls
        def ready(): self.fixed=self.signature()
        stage_without_render(cap,lambda:cap._render_arm(self.plan,self.boxes,"pbr2x",
            {entry:i for i,entry in enumerate(group)}),ready)
        if cap._render_calls!=before: raise RuntimeError("Staging unexpectedly rendered")
        self.stage("native_staged_without_render",contexts=4,native_render_calls=0)

    def render(self, *, first):
        cap = self.cap
        if first:
            group=self._prepare()
            cap.reader,cap.stage = self,self._observe
            self.renderer_attempts.append(cap.s.render.engine)
            _,report = cap._render_arm(self.plan,self.boxes,"pbr2x",{entry:i for i,entry in enumerate(group)})
            records = self._records(self.captured); self.captured = None
            report["source"] = "Original pool _render_arm; diagnostic extra raw Depth read excluded from native report"
            report["invalid_native_coverage"] = {key:value["invalid_native_coverage"].tolist() for key,value in records.items()}
            return records,report
        self._observe("pre_render",engine=cap.s.render.engine)
        self.update_passes(); self.bpy.context.view_layer.update()
        self.renderer_attempts.append(cap.s.render.engine)
        tick = time.monotonic(); self.bpy.ops.render.render(); rendered = time.monotonic()
        cap._render_calls += 1
        fields = self.original_reader.read_native({name:cap._owned_field(name)
            for name in ("rgba","zaid","weight","team")},(self.plan.width,self.plan.height))
        records = self._records(fields)
        return records,dict(render_seconds=rendered-tick,read_and_crop_seconds=time.monotonic()-rendered,
            width=self.plan.width,height=self.plan.height,entries=4,raw_depth_diagnostic=True,
            invalid_native_coverage={key:value["invalid_native_coverage"].tolist() for key,value in records.items()})

    def archive(self,label,records):
        tick = time.monotonic(); paths=[]
        for entry,record in records.items():
            path = self.out/(label+"_"+entry+".npz")
            if path.exists(): raise FileExistsError("Preserve previous numeric evidence")
            self.np.savez_compressed(path,**record); paths.append(path.name)
        return dict(files=paths,seconds=time.monotonic()-tick)

    def compare(self,records,reference):
        return {key:compare_fields(value,reference[key],self.np) for key,value in records.items()}

    def finish_packed(self):
        self.cap.reader,self.cap.stage = self.original_reader,self.original_stage
        self.captured = None
        errors=[]
        if self.aux is not None:
            try:
                self.cap.s.node_tree.nodes.remove(self.aux); self.aux = None
            except Exception as error: errors.append(error)
        if self.layout is not None:
            try:
                self.cap._field_layout(self.layout); self.layout = None
            except Exception as error: errors.append(error)
        for restore in (self.cap.restore_single,self.camera.restore):
            try: restore()
            except Exception as error: errors.append(error)
        if errors: raise ExceptionGroup("Packed diagnostic cleanup failed",errors)

    def whole_controls(self,configure):
        rows=[]
        for engine in ("CYCLES","BLENDER_EEVEE_NEXT"):
            settings=configure(self.scene,engine); self.update_passes()
            tick=time.monotonic()
            _,info,fields=self.cap.direct_reference(CASES[0],0,2,whole=True)
            elapsed=time.monotonic()-tick
            path=self.out/(engine+"_whole_actor.npz")
            self.np.savez_compressed(path,rgba=fields[0],depth=fields[1],team=fields[2],origin=info["origin"])
            rows.append(dict(engine=engine,settings=settings,seconds=elapsed,file=path.name,
                scope="Separate whole actor, not matched packed-film coordinates or hot timing"))
        return rows

    def close(self): self.finish_packed()
    def verify(self): return self.cap.verify()


def main(*,experiment_factory=None,adapter_factory=None,extra_sources=(),maximum_job_bytes=MAX_JOB_BYTES):
    if (experiment_factory is not None and not callable(experiment_factory)) or (adapter_factory is not None and not callable(adapter_factory)):
        raise ValueError("Optional finite experiment/adapter factories must be callable")
    if type(maximum_job_bytes) is not int or not 0<maximum_job_bytes<=MAX_JOB_BYTES:
        raise ValueError("Finite worker budget may only strengthen the existing cap")
    extras=tuple(Path(p).resolve() for p in extra_sources)
    if len(extras)>2 or any(not p.is_relative_to(ROOT) or p.suffix!=".py" for p in extras):
        raise ValueError("At most two explicit repository Python helpers required")
    parser=argparse.ArgumentParser()
    for name in ("start-token","out","scratch","cache"): parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--sequence",choices=("matched","eevee-only"),default="matched")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0,str(HERE))
    from hybrid_batch_probe import (validate_paths,pin_sources,source_paths,StageLog,current_memory_sampler)
    from material_probe import await_start
    from execution_inputs import ExecutionInputs
    out,scratch,cache=validate_paths(args.out,args.scratch,args.cache)
    pins=pin_sources(args.source_ref,paths=source_paths()+[Path(__file__),HERE/"eevee_probe.py",HERE/"execution_inputs.py",*extras])
    execution=ExecutionInputs(ROOT,args.source_ref,"lance_walk")
    await_start(args.start_token)
    budget=validate_budget(json.loads(args.start_token.read_text())["jobCommitLimitBytes"])
    if budget>maximum_job_bytes: raise RuntimeError("Hard Job exceeds this experiment's stricter cap")
    out.mkdir(parents=True,exist_ok=True)
    sample,startup=current_memory_sampler(); stages=StageLog(out/"stages.jsonl",sample)
    began=time.monotonic()
    cap=None; result=dict(complete=False,source_ref=args.source_ref,source_files=pins,
        cases=CASES,faces=FACES,phase=96,sequence=args.sequence,hard_job_limit_bytes=budget,memory_startup=startup)
    try:
        import bpy
        import numpy as np
        import hybrid_batch
        from eevee_probe import configure_engine
        from native_packet import encode
        from source_refs import load_prepared
        from view_probe import verified_preparation
        def loaded_sources():
            return [Path(m.__file__) for m in list(sys.modules.values()) if isinstance(getattr(m,"__file__",None),str)
                and Path(m.__file__).is_relative_to(ROOT) and Path(m.__file__).suffix==".py"]
        pins.update(pin_sources(args.source_ref,paths=loaded_sources()))
        loadout=sys.modules["loadout"]
        def hit_only(path,root,loadout,**kwargs):
            def refuse(): raise RuntimeError("Existing prepared cache HIT required")
            return load_prepared(path,root,loadout,discovery_context_factory=refuse)
        identity=lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer()) for s in bpy.data.scenes))
        prepared,preparation=verified_preparation(hit_only,cache,ROOT,loadout,identity)
        if not preparation["first"]["hit"]: raise RuntimeError("Prepared cache must HIT")
        item=next(row for row in json.loads((ROOT/"art/cataphract/production/full_variants_20261028/inputs.json").read_text())["actions"] if row["action"]=="lance_walk")
        stages("before_constructor")
        cap=hybrid_batch.create_capture(item,scratch,selected=CASES,prepared=prepared,encoder=encode,
            max_contexts=4,max_pixels=2**20,tile_width=1024,stage=stages)
        execution.verify("after-construction")
        pins.update(pin_sources(args.source_ref,paths=loaded_sources()))
        stages("after_constructor"); cap.snapshot(item["frames"][96])
        result=(experiment_factory or EeveeBatchExperiment)((adapter_factory or NativeBatchAdapter)(cap,bpy,np,out,stages),configure_engine,out,stages,
            sequence=args.sequence).run()
        result.update(preparation=preparation,phase=96,cases=CASES,faces=FACES,
            native_link_routing="Read-back native receiver/blocker collections and INCLUDE states; GPU bitsets not exposed/read",
            memory_startup=startup,hard_job_limit_bytes=budget)
    except Exception as error:
        result["complete"],result["worker_error"]=False,repr(error)
        (out/"WORKER_FAILED.log").write_text(traceback.format_exc(),encoding="utf-8")
    finally:
        if cap is not None:
            try:
                if "source_guard" not in result: result["source_guard"]=cap.verify()
            except Exception as error: result["complete"],result["source_guard_error"]=False,repr(error)
            try:
                result["pool_cleanup"]=cap.close()
                if result["pool_cleanup"].get("complete") is not True: raise RuntimeError("Pool ownership cleanup incomplete")
            except Exception as error: result["complete"],result["cleanup_error"]=False,repr(error)
        try:
            loaded=[Path(m.__file__) for m in list(sys.modules.values()) if isinstance(getattr(m,"__file__",None),str)
                and Path(m.__file__).is_relative_to(ROOT) and Path(m.__file__).suffix==".py"]
            pins.update(pin_sources(args.source_ref,paths=loaded))
            if pin_sources(args.source_ref,paths=[ROOT/p for p in pins])!=pins: raise RuntimeError("Executed sources changed")
            execution.verify("final-close")
        except Exception as error: result["complete"],result["source_input_error"]=False,repr(error)
        result.update(source_ref=args.source_ref,source_files=pins,execution_inputs=execution.receipt(),
            schema="cat-finite-eevee-batch-contingency/1",stage_memory=stages.summary(),
            worker_total_seconds=time.monotonic()-began,installed=False,quality_equivalence_verified=False,promoted=False)
        stages.close(); publish(out,result)
    if not result["complete"]: raise RuntimeError("Finite engine experiment incomplete; inspect retained COMPARISON.json")
    print(json.dumps(dict(comparison=str(out/"COMPARISON.json"),complete=True,quality_equivalence_verified=False)))


if __name__=="__main__": main()
