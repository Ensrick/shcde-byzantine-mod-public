"""Native170-image header oracle, then exact no-decode guard benchmark.

No catalog publishes before all original images have been observed and every
eligible parsed dimension/hash matches the original decoder. No GPU draws.
"""
import argparse
from contextlib import contextmanager
import copy
from dataclasses import asdict
import hashlib
import inspect
import json
import marshal
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FROZEN=ROOT/"art/cataphract/production/full_variants_20261028"


class GuardProfiler:
    """Six synchronous call adapters; no per-call files, payloads or results kept."""
    def __init__(self,targets,*,identity,clock_ns=time.perf_counter_ns):
        if (not 1<=len(targets)<=6 or len({(id(o),a) for _,o,a in targets})!=len(targets)
                or len({label for label,_,_ in targets})!=len(targets)):
            raise ValueError("One finite unique native guard target set required")
        self.targets,self.identity,self.clock=tuple(targets),identity,clock_ns
        self.rows={label:dict(calls=0,errors=0,inclusive_ns=0,exclusive_ns=0,maximum_ns=0)
                   for label,_,_ in targets}
        self.stack,self.edges,self.originals,self.wrappers=[],{},[],[]
        self.active=self.used=False

    def _check(self):
        if not self.active or threading.get_ident()!=self.thread or self.identity()!=self.scene:
            raise RuntimeError("Guard profiler Main/scene/thread/lifetime changed")

    def _wrap(self,label,original):
        def measured(*args,**kwargs):
            self._check()
            row=self.rows[label]
            if row["calls"]>=100000 or len(self.stack)>=64:
                raise RuntimeError("Guard profiler bounded call/depth limit exceeded")
            parent=self.stack[-1] if self.stack else None
            if parent is not None:
                edge=(parent["label"],label);self.edges[edge]=self.edges.get(edge,0)+1
            frame=dict(label=label,children=0,start=self.clock())
            self.stack.append(frame);row["calls"]+=1
            try:
                return original(*args,**kwargs)  # Preserve exact object/exception forwarding.
            except BaseException:
                row["errors"]+=1
                raise
            finally:
                elapsed=self.clock()-frame["start"]
                if elapsed<frame["children"] or self.stack.pop() is not frame:
                    raise RuntimeError("Guard profiler clock/stack invariant failed")
                row["inclusive_ns"]+=elapsed
                row["exclusive_ns"]+=elapsed-frame["children"]
                row["maximum_ns"]=max(row["maximum_ns"],elapsed)
                if parent is not None:parent["children"]+=elapsed
        measured._guard_profile_wrapper=True
        return measured

    def __enter__(self):
        if self.active or self.used:raise RuntimeError("Guard profiler cannot be reused or nested")
        self.scene,self.thread=self.identity(),threading.get_ident()
        self.provenance={}
        for label,owner,attr in self.targets:
            original=getattr(owner,attr)
            if getattr(original,"_guard_profile_wrapper",False):
                raise RuntimeError("Nested guard profiler target refused")
            if not inspect.isfunction(original):raise TypeError("Actual Python guard function required")
            path=Path(inspect.getfile(original)).resolve()
            self.provenance[label]=dict(path=str(path),file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                first_line=original.__code__.co_firstlineno,name=original.__name__,
                code_sha256=hashlib.sha256(marshal.dumps(original.__code__)).hexdigest())
            self.originals.append((owner,attr,original))
        self.active=self.used=True;self.started=self.clock()
        try:
            for (label,_,_), (owner,attr,original) in zip(self.targets,self.originals):
                wrapper=self._wrap(label,original);self.wrappers.append(wrapper);setattr(owner,attr,wrapper)
        except BaseException:
            for owner,attr,original in self.originals:setattr(owner,attr,original)
            self.active=False
            raise
        return self

    def __exit__(self,kind,value,traceback):
        problem=None
        try:
            self._check()
            if self.stack:raise RuntimeError("Guard profiler has an active native call")
            for (owner,attr,_),wrapper in zip(self.originals,self.wrappers):
                if getattr(owner,attr) is not wrapper:
                    raise RuntimeError("Foreign guard wrapper outlived scoped profiler")
        except BaseException as error:problem=error
        finally:
            for owner,attr,original in self.originals:setattr(owner,attr,original)
            self.active=False;self.wall_ns=self.clock()-self.started
        if problem is not None:
            if kind is None:raise problem
            if hasattr(value,"add_note"):value.add_note("Guard profiler cleanup: "+str(problem))
        return False

    def report(self):
        exclusive=sum(row["exclusive_ns"] for row in self.rows.values())
        if self.active or exclusive>self.wall_ns:
            raise RuntimeError("Guard profiler wall accounting is invalid")
        return dict(functions=copy.deepcopy(self.rows),source_provenance=self.provenance,
            nested_edges=[dict(parent=p,child=c,calls=n) for (p,c),n in sorted(self.edges.items())],
            wall_ns=self.wall_ns,summed_exclusive_ns=exclusive,
            uninstrumented_and_wrapper_residual_ns=self.wall_ns-exclusive,
            residual_scope="Uninstrumented guard/eviction/fist/source work plus instrumentation/setup cost",
            instrumentation_overhead_isolated=False,all_callables_restored=True,
            results_retained=0,per_call_io=False)


def native_profile_targets(native):
    """Refuse a similarly named/common namespace from another art helper."""
    common=(ROOT/"art/cataphract/candidates/rear_trim_r7/common.py").resolve()
    original=(ROOT/"art/cataphract/review/relaxed_idle_r109/native.py").resolve()
    if Path(native.c.__file__).resolve()!=common:
        raise RuntimeError("Underived rear_trim_r7 common namespace required")
    targets=(("n.c.mesh_hash",native.c,"mesh_hash"),("n.c.digest",native.c,"digest"),
             ("n.graph",native,"graph"),("n.sha_image",native,"sha_image"),
             ("n.action_hash",native,"action_hash"),("n.sha",native,"sha"))
    for label,owner,name in targets:
        fn=getattr(owner,name)
        expected=common if owner is native.c else original
        if name=="sha_image":expected=Path(__file__).resolve()  # Current qualified temporary_hash adapter.
        if Path(inspect.getfile(fn)).resolve()!=expected:
            raise RuntimeError("Unexpected actual guard function source: "+label)
        if name!="sha_image" and fn.__globals__ is not vars(owner):
            raise RuntimeError("Guard function is detached from its original namespace: "+label)
    return targets


@contextmanager
def temporary_hash(native, callback, identity):
    original, scene, thread = native.sha_image, identity(), threading.get_ident()
    def checked(image):
        if identity()!=scene or threading.get_ident()!=thread:
            raise RuntimeError("Header guard Main/scene/thread changed")
        result=callback(image)
        if identity()!=scene: raise RuntimeError("Header guard Main/scene changed")
        return result
    native.sha_image=checked
    try:
        yield
    finally:
        replaced=native.sha_image is not checked
        native.sha_image=original
        if replaced: raise RuntimeError("Header guard adapter was not restored by inner scope")


class NativeObserver:
    def __init__(self, original, digest, headers):
        self.original,self.digest,self.headers=original,digest,headers
        self.calls,self.rows,self.images=0,{},{}

    def __call__(self,image):
        self.calls+=1
        original=self.original(image)  # Actual decoder/hash, before existing eviction.
        pointer=image.as_pointer()
        if type(pointer) is not int or pointer<=0: raise RuntimeError("Live image required")
        if pointer in self.images and image!=self.images[pointer]:
            raise RuntimeError("Image pointer recycled within native oracle")
        if pointer not in self.rows and len(self.rows)>=170: raise RuntimeError("Image oracle bound exceeded")
        row=dict(pointer=pointer,name=image.name,native_size=list(image.size),
                 original_sha256=original,mismatch=False)
        try:
            payload=self.headers.image_payload(image)
            proposed=self.headers.native_hash(payload,self.digest)
            row.update(header=asdict(payload.header),payload_sha256=payload.sha256,
                payload_bytes=payload.length,source=payload.source,colorspace=payload.colorspace,
                proposed_sha256=proposed,fallback_reason=None,
                mismatch=payload.header.size!=row["native_size"] or proposed!=original)
        except (self.headers.UnsupportedHeader,AttributeError) as error:
            row["fallback_reason"]=str(error)
        if pointer in self.rows:
            prior=self.rows[pointer]
            if row!=prior:
                prior["mismatch"]=True
                prior["repeated_observation_changed"]=True
        else:
            self.rows[pointer],self.images[pointer]=row,image
        return original


def guard_value(capture):
    result=copy.deepcopy(capture.verify())
    diagnostics=result.pop("cache_only_candidate")
    return result,diagnostics


def image_bindings(capture,bpy):
    return {name:[(node.name,node.image.as_pointer() if node.image else None)
        for node in bpy.data.materials[name].node_tree.nodes if node.type=="TEX_IMAGE"]
        for name in capture.session.source_graphs if bpy.data.materials[name].node_tree is not None}


def pin(path,source_ref):
    canonical=subprocess.check_output(["git","-C",str(ROOT),"show",source_ref+":"+
        path.relative_to(ROOT).as_posix()],creationflags=subprocess.CREATE_NO_WINDOW)
    data=path.read_bytes()
    if data.replace(b"\r\n",b"\n")!=canonical: raise RuntimeError("Uncommitted helper: "+str(path))
    return hashlib.sha256(data).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out","scratch"):
        parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--profile-guard",action="store_true",help="Profile one additional qualified guard")
    parser.add_argument("--cache",type=Path,
        default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0,str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    import bpy
    import image_headers as headers
    from selective import SelectiveCapture
    from source_refs import load_prepared
    from view_probe import committed_helpers,helper_hashes,verified_preparation
    work=(ROOT/"_work").resolve(); fast=work/"cataphract-fast-export-20261102"
    native_work=work/"cataphract-full-variants-20261028"
    out,scratch,cache=args.out.resolve(),args.scratch.resolve(),args.cache.resolve()
    if (not re.fullmatch("[0-9a-f]{40}",args.source_ref) or out==work or not out.is_relative_to(work)
            or scratch==native_work or not scratch.is_relative_to(native_work)
            or out==scratch or out.is_relative_to(scratch) or scratch.is_relative_to(out)
            or not cache.is_relative_to(fast)):
        raise ValueError("Committed source and separate owned output/scratch/cache required")
    for path in (out,scratch):
        if path.exists() and any(path.iterdir()): raise ValueError("Preserve old output; choose empty paths")
        path.mkdir(parents=True,exist_ok=True)
    helpers=committed_helpers(args.source_ref)
    own={name:pin(HERE/name,args.source_ref) for name in ("image_headers.py","header_probe.py")}
    loadout=sys.modules["loadout"]
    if Path(loadout.__file__).resolve()!=FROZEN/"loadout.py": raise RuntimeError("Native loadout required")
    native=loadout.n
    original_path=Path(inspect.getfile(native.sha_image)).resolve()
    if original_path!=(ROOT/"art/cataphract/review/relaxed_idle_r109/native.py").resolve():
        raise RuntimeError("Actual original native image hash required")
    original_source_sha=pin(original_path,args.source_ref)
    began=time.monotonic()
    identity=lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer()) for s in bpy.data.scenes))
    prepared,preparation=verified_preparation(load_prepared,cache,ROOT,loadout,identity)
    item=next(x for x in json.loads((FROZEN/"inputs.json").read_text())["actions"] if x["action"]=="lance_walk")
    start=time.monotonic()
    capture=SelectiveCapture(item,scratch,selected=["horse_Bay"],prepared=prepared)
    construction_seconds=time.monotonic()-start
    if capture.rows or capture.tiles or capture.clones: raise RuntimeError("No snapshots/draws permitted")
    bindings=image_bindings(capture,bpy); original=native.sha_image
    observer=NativeObserver(original,native.c.digest,headers)
    start=time.monotonic()
    try:
        with temporary_hash(native,observer,identity):
            validation,validation_diagnostics=guard_value(capture)
        validation_seconds=time.monotonic()-start
        proof=dict(schema=headers.SCHEMA,logical_checks=observer.calls,unique_image_ids=len(observer.rows),
            source_guard_passed=True,source_ref=args.source_ref,blender_build=str(bpy.app.build_hash),
            main_identity=identity(),
            blender_version=bpy.app.version_string,original_hash_source_sha256=original_source_sha,
            image_header_helper_sha256=own["image_headers.py"],source_helpers=helpers)
        registry=headers.VerifiedRegistry.from_native_oracle(list(observer.rows.values()),proof)
    except Exception as error:
        (out/"VALIDATION_FAILED.json").write_text(json.dumps(dict(error=repr(error),
            calls=observer.calls,images=list(observer.rows.values()),catalog_published=False),indent=2)+"\n")
        raise
    # Only this path can publish a registry; parser-only and partial proofs cannot.
    (out/"CATALOG.json").write_text(json.dumps(registry.catalog(),indent=2)+"\n")
    formatter=headers.HeaderFormatter(original,native.c.digest,registry,scene_identity=identity)
    start=time.monotonic()
    with temporary_hash(native,formatter,identity):
        candidate,candidate_diagnostics=guard_value(capture)
    candidate_seconds=time.monotonic()-start
    # Bare original third guard avoids charging oracle instrumentation as speedup.
    start=time.monotonic()
    baseline,baseline_diagnostics=guard_value(capture)
    baseline_seconds=time.monotonic()-start
    profile=None
    if args.profile_guard:
        common_path=(ROOT/"art/cataphract/candidates/rear_trim_r7/common.py").resolve()
        common_sha=pin(common_path,args.source_ref)
        # Resolve digest dynamically so its actual module adapter sees calls
        # inside HeaderFormatter, rather than bypassing it via a stored function.
        profiled_formatter=headers.HeaderFormatter(original,lambda value:native.c.digest(value),registry,
            scene_identity=identity)
        with temporary_hash(native,profiled_formatter,identity):
            with GuardProfiler(native_profile_targets(native),identity=identity) as profiler:
                profiled_guard,profiled_diagnostics=guard_value(capture)
        profile=profiler.report()
        profile.update(guard_exact=profiled_guard==baseline,
            logical_image_checks=profiled_diagnostics["image_scopes"][-1]["original_hash_calls"],
            formatter=profiled_formatter.report(),common_source_sha256=common_sha,
            common_source_unchanged=pin(common_path,args.source_ref)==common_sha,
            compared_to_unprofiled_guard_seconds=candidate_seconds)
    counts=[d["image_scopes"][-1]["original_hash_calls"] for d in
            (validation_diagnostics,candidate_diagnostics,baseline_diagnostics)]
    checks=dict(all170_native_oracle=True,all246_logical_checks=counts==[246]*3
        and observer.calls==246 and formatter.logical_calls==246,
        supported_native_payloads_present=bool(registry.entries),fast_hashes_exercised=formatter.fast_calls>0,
        every_guard_field_exact=validation==candidate==baseline,
        image_node_bindings_unchanged=image_bindings(capture,bpy)==bindings,
        original_hash_restored=native.sha_image is original,no_draw_rows=len(capture.rows)==0,
        profile_exact_and_restored=profile is None or (profile["guard_exact"]
            and profile["logical_image_checks"]==246 and profile["formatter"]["logical_calls"]==246
            and profile["all_callables_restored"] and profile["common_source_unchanged"]),
        helpers_unchanged=helper_hashes()==helpers and all(pin(HERE/n,args.source_ref)==v for n,v in own.items())
            and pin(original_path,args.source_ref)==original_source_sha)
    result=dict(schema="cat-native-image-header-probe/1",source_ref=args.source_ref,helpers=helpers,
        worker_sources=own,original_hash_source_sha256=original_source_sha,preparation=preparation,
        construction_seconds=construction_seconds,validation_seconds=validation_seconds,
        validation_timing_includes="Original guard plus per-image header oracle instrumentation",
        candidate_seconds=candidate_seconds,bare_original_seconds=baseline_seconds,
        elapsed_ratio=baseline_seconds/candidate_seconds if candidate_seconds else None,
        total_seconds=time.monotonic()-began,formatter=formatter.report(),checks=checks,
        original_guard=baseline,candidate_guard=candidate,validation_guard=validation,
        diagnostics=dict(validation=validation_diagnostics,candidate=candidate_diagnostics,baseline=baseline_diagnostics),
        images=list(observer.rows.values()),catalog_payloads=len(registry.entries),
        no_image_or_node_mutation=True,render_calls=0,constructor_acceleration_integrated=False,
        optional_guard_profile=profile,
        installed=False,full_budget_qualified=False)
    (out/"RESULT.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(result=str(out/"RESULT.json"),checks=checks,formatter=formatter.report(),
        bare_original_seconds=baseline_seconds,candidate_seconds=candidate_seconds)),flush=True)
    if not all(checks.values()): raise RuntimeError("Header guard failed; preserve RESULT.json")


if __name__=="__main__":main()
