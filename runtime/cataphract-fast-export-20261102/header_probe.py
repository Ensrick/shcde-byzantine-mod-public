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
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FROZEN=ROOT/"art/cataphract/production/full_variants_20261028"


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
    counts=[d["image_scopes"][-1]["original_hash_calls"] for d in
            (validation_diagnostics,candidate_diagnostics,baseline_diagnostics)]
    checks=dict(all170_native_oracle=True,all246_logical_checks=counts==[246]*3
        and observer.calls==246 and formatter.logical_calls==246,
        supported_native_payloads_present=bool(registry.entries),fast_hashes_exercised=formatter.fast_calls>0,
        every_guard_field_exact=validation==candidate==baseline,
        image_node_bindings_unchanged=image_bindings(capture,bpy)==bindings,
        original_hash_restored=native.sha_image is original,no_draw_rows=len(capture.rows)==0,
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
        installed=False,full_budget_qualified=False)
    (out/"RESULT.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(result=str(out/"RESULT.json"),checks=checks,formatter=formatter.report(),
        bare_original_seconds=baseline_seconds,candidate_seconds=candidate_seconds)),flush=True)
    if not all(checks.values()): raise RuntimeError("Header guard failed; preserve RESULT.json")


if __name__=="__main__":main()
