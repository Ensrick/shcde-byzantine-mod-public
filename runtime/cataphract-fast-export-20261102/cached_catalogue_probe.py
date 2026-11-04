"""Finite diagnostic native cache pilot; Root launches after prerequisite gates.

Cache acceptance separately requires the full compact API and both original
ordinary/resident592-view native quality gates. This worker never grants that
acceptance or a fresh-unit deadline. It uses one original plan/phase96 only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[1]
MAX_REPORT = 8*2**20
MAX_OBSERVED_PACKETS = 128*2**20


def need(value, message):
    if not value: raise RuntimeError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def publish(path, value):
    raw=(json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT and not path.exists(), "Bounded fresh cache-pilot report required")
    pending=path.with_suffix(path.suffix+".pending")
    with pending.open("xb") as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    pending.rename(path)


class ObservedPacketBudget:
    def __init__(self): self.bytes=0
    def reserve(self, count):
        need(type(count) is int and count > 0 and self.bytes+count <= MAX_OBSERVED_PACKETS,
            "Finite cache-pilot packet observation budget exceeded")
        self.bytes+=count


def run_lifetime(runtime, store, output, scratch, label, *, width, plan_index,
                 budget, reference=None, expect_corruption=False):
    """One independent native source/backend/pool lifetime; no hidden reuse."""
    output.mkdir();scratch.mkdir()
    result=dict(label=label, width=width, complete=False, errors=[], cleanup_errors=[],
        phase=96, original_plan=plan_index, packets=[], render_calls=0,
        cache_acceptance=False, quality_equivalence_verified=False, fresh_unit_qualified=False)
    snapshot=cap=cache=backend=None
    began=time.monotonic()
    try:
        snapshot=runtime.snapshot(scratch);snapshot.load()
        cap=runtime.capture(snapshot, width)
        pending=runtime.pending(store, output/"pending")
        cache=runtime.session(cap,store,pending,renderer_semantics=runtime.renderer,
            encoder_semantics=runtime.encoder_scope)
        result["entry_input_proof"]=snapshot.input_proof()
        def consume(case, face, packet, info):
            budget.reserve(len(packet))
            identity=(case,face)
            need(info["phase"] == 96 and info["scale"] == 2 and info["raw_fields_available"] is False
                and not any((row["case"],row["facing"]) == identity for row in result["packets"]),
                "Exact unique packet-only native delivery required")
            if reference is not None:
                need(identity in reference, "Hit emitted a view outside the cold native plan")
                path=reference[identity]
                need(path.is_file() and path.stat().st_size == len(packet), "Cold native packet extent changed")
                with path.open("rb") as stream: before=stream.read(len(packet)+1)
                need(before == packet, "Hit bytes differ from the actual cold native packet")
            key=cache.current["keys"][identity]
            result["packets"].append(dict(info, sha256=hashlib.sha256(packet).hexdigest(),
                dependency_sha256=key["sha256"]))
        backend=runtime.backend(cap,"pbr2x",cap.verify,packet_cache=cache)
        with backend:
            result["stats"]=cap.stream_cached_packets(consume,cache,plan_indices=(plan_index,))
        need(not expect_corruption, "Intentionally corrupted cache did not refuse")
    except BaseException as error:
        if expect_corruption and isinstance(error,ValueError) and "Stored packet content SHA256 differs" in str(error):
            result["expected_corruption_refusal"]=dict(complete=True, reason=str(error))
        else:
            result["errors"].append(repr(error));result["traceback"]=traceback.format_exc()[-32768:]
    finally:
        if backend is not None and not backend.closed:
            try:backend.close()
            except BaseException as error:result["cleanup_errors"].append("backend: "+repr(error))
        if backend is not None:
            result["backend"]=backend.record;result["render_calls"]=backend.calls
        backend_unresolved=backend is not None and not backend.closed
        if snapshot is not None and snapshot.loaded and not snapshot.closed and not backend_unresolved\
                and (cap is None or cap.render_backend is None):
            try:result["exit_input_proof"]=snapshot.input_proof();result["input_files_after"]=snapshot.bundle.verify_files()
            except BaseException as error:result["errors"].append("input bookend: "+repr(error))
        if cap is not None:
            if backend_unresolved or cap.render_backend is not None:
                result["cleanup_errors"].append("Backend remains live; pool and source closure deferred")
            else:
                try:
                    result["pool_cleanup"]=cap.close()
                    need(result["pool_cleanup"].get("complete") is True
                        and result["pool_cleanup"].get("remaining_owned_ids") == 0,"Pool owner did not close")
                except BaseException as error:result["cleanup_errors"].append("pool: "+repr(error))
        if snapshot is not None:
            if result["cleanup_errors"]:
                result["cleanup_errors"].append("Source closure deferred after unresolved pool/backend failure")
            else:
                try:
                    result["source_cleanup"]=snapshot.close()
                    need(result["source_cleanup"].get("complete") is True
                        and result["source_cleanup"].get("remaining_owned_ids") == 0,"Source owner did not close")
                except BaseException as error:result["cleanup_errors"].append("source: "+repr(error))
    if not result["errors"] and not result["cleanup_errors"]:
        try:
            need(backend is not None and backend.closed and backend.record.get("complete") is True
                and backend.record.get("pre_close_guard_passed") is True,"Actual backend/source pre-close proof required")
            if expect_corruption:
                need(result.get("expected_corruption_refusal",{}).get("complete") is True
                    and not result["packets"] and backend.calls == cap._render_calls == 0,
                    "Corruption must refuse before GPU work or packet emission")
            else:
                need(result["packets"] and len(result["packets"]) == result["stats"]["views"]
                    and len(result["stats"]["batches"]) == 1,"One complete original native plan required")
                result["execution_source_bookend"]=runtime.source_bookend()
                need(result["execution_source_bookend"].get("complete") is True,
                    "Fresh executed-source proof required before cache publication")
                result["publication"]=cache.publish_closed(pool_cleanup=result["pool_cleanup"],
                    source_cleanup=result["source_cleanup"],producer_ref=runtime.source_ref)
            result["complete"]=True
        except BaseException as error:result["errors"].append("closed validation/publication: "+repr(error))
    result["seconds"]=time.monotonic()-began
    return result


def corrupt_owned_payload(store, cold):
    row=cold["packets"][0];key=row["dependency_sha256"]
    need(len(key) == 64 and all(c in "0123456789abcdef" for c in key),"Known owned cache identity required")
    path=store._safe(store.root/key[:2]/key/"payload.bin")
    need(path.is_file() and path.lstat().st_nlink == 1
        and 16 < path.stat().st_size == row["bytes"] <= store.maximum,
        "Exclusive owned generated payload required for corruption control")
    before=hashlib.sha256(path.read_bytes()).hexdigest()
    need(before == row["sha256"],"Refuse modifying a cache payload changed by another owner")
    with path.open("r+b") as stream:
        stream.seek(-1,2);value=stream.read(1);stream.seek(-1,2)
        stream.write(bytes([value[0]^1]));stream.flush();os.fsync(stream.fileno())
    return dict(dependency_sha256=key,before_sha256=before,
        after_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,
        source_assets_touched=False,intentionally_corrupt_diagnostic_cache=True)


def run_pilot(runtime, store, output, scratch, *, plan_index):
    budget=ObservedPacketBudget()
    result=dict(schema="cat-native-cache-pilot/1",complete=False,errors=[],cases=[],phase=96,
        original_plan=plan_index,cache_acceptance=False,quality_equivalence_verified=False,
        complete_bank=False,fresh_unit_qualified=False,installed=False,
        cross_process_cache_qualified=False,
        acceptance_prerequisites=["Full compact API pass", "Ordinary and resident original592-view native quality gates"])
    try:
        def case(label,width,**options):
            value=run_lifetime(runtime,store,output/label,scratch/label,label,width=width,
                plan_index=plan_index,budget=budget,**options)
            result["cases"].append(value)
            need(value["complete"],"Native cache "+label+" lifetime failed; evidence retained")
            return value
        cold=case("cold",1024)
        need(cold["render_calls"] == cold["stats"]["cache_misses"] == 1
            and all(not row["cache_hit"] for row in cold["packets"]),"Cold native plan must render exactly once")
        reference={(row["case"],row["facing"]): output/"cold"/"pending"/row["dependency_sha256"]/"payload.bin"
            for row in cold["packets"]}
        hit=case("hit",1024,reference=reference)
        need(hit["render_calls"] == 0 and hit["stats"]["cache_hits"] == 1
            and len(hit["packets"]) == len(cold["packets"]) and all(row["cache_hit"] for row in hit["packets"]),
            "Exact native hit must skip every GPU render")
        changed=case("changed_film",1008)
        need(changed["render_calls"] == changed["stats"]["cache_misses"] == 1
            and all(not row["cache_hit"] for row in changed["packets"]),"Actual film width change must miss")
        result["corruption_control"]=corrupt_owned_payload(store,cold)
        case("corrupt",1024,expect_corruption=True)
        result["complete"]=True
    except BaseException as error:result["errors"].append(repr(error))
    result["observed_packet_bytes"]=budget.bytes
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("start-token","out","scratch","input"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--plan-index",type=int,default=0)
    parser.add_argument("--resident",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    from hybrid_batch_probe import pin_sources,current_memory_sampler,StageLog,source_paths
    from assembly_probe import await_budget
    from catalogue_gpu_probe import MAX_JOB_BYTES
    helpers=[HERE/name for name in ("cached_catalogue_probe.py","cached_catalogue_export.py","compact_packet_keys.py",
        "pending_packet_publications.py","exact_packet_store.py","catalogue_pool.py","catalogue_snapshot.py",
        "catalogue_thread_role.py","pool_readback.py","cycles_readback.py","resident_pool.py","native_packet.py",
        "shield_frozen_render.py","catalogue_gpu_probe.py")]
    pins=pin_sources(args.source_ref,paths=source_paths()+helpers)
    limit=await_budget(args.start_token)
    need(type(limit) is int and 0 < limit <= MAX_JOB_BYTES and type(args.plan_index) is int and args.plan_index >= 0,
        "Existing finite GPU Job and original nonnegative plan index required")
    sample,startup=current_memory_sampler()
    need(sample()["job_limit_bytes"] == limit,"Actual cache-pilot hard Job differs from START")
    work=(ROOT/"_work/cataphract-fast-export-20261102").resolve()
    output,scratch,input_dir=(value.resolve() for value in (args.out,args.scratch,args.input))
    paths=(output,scratch,input_dir)
    need(all(path != work and path.is_relative_to(work) for path in paths)
        and all(not a.is_relative_to(b) for a in paths for b in paths if a != b)
        and len(set(paths)) == 3,"Separate protected input and owned fresh output/scratch required")
    for path in (output,scratch):
        path.mkdir(parents=True,exist_ok=True);need(not any(path.iterdir()),"Preserve prior native cache evidence")
    import bpy
    import numpy as np
    from catalogue_snapshot import CatalogueSnapshot
    from cached_catalogue_export import PacketCacheSession,cached_capture_class,cached_backend_class
    from exact_packet_store import ExactPacketStore
    from pending_packet_publications import DeferredPacketPublications
    from native_packet import encode
    from catalogue_thread_role import Cpu1ToGpu2Role
    from shield_frozen_render import DeviceScope
    role=Cpu1ToGpu2Role.from_start_token(args.start_token)
    stage=StageLog(output/"stages.jsonl",sample)
    source_names=("hybrid_batch.py","view_batch.py","native_scale_probe.py","catalogue_pool.py","pool_readback.py",
        "cycles_readback.py","render_catalog.py","frozen_pose.py","frozen_shader_fields.py","variant_materials.py")
    renderer_files=[HERE/name for name in source_names]
    renderer_files.append(ROOT/"art/cataphract/production/full_variants_20261028/tiled_capture.py")
    if args.resident:renderer_files += [HERE/"resident_pool.py",HERE/"camera_geometry_keeper.py"]
    renderer_pins=pin_sources(args.source_ref,paths=renderer_files)
    encoder_pins=pin_sources(args.source_ref,paths=[HERE/"native_packet.py"])
    factory=cached_capture_class(resident=args.resident)
    def source_bookend():
        loaded=[Path(module.__file__).resolve() for module in tuple(sys.modules.values())
            if isinstance(getattr(module,"__file__",None),str) and Path(module.__file__).suffix == ".py"
            and Path(module.__file__).resolve().is_relative_to(ROOT)]
        pins.update(pin_sources(args.source_ref,paths=loaded))
        need(pin_sources(args.source_ref,paths=[ROOT/name for name in pins]) == pins,"Executed cache source changed")
        return dict(complete=True,source_ref=args.source_ref,source_files=dict(pins))
    runtime=SimpleNamespace(source_ref=args.source_ref,renderer=None,source_bookend=source_bookend,
        encoder_scope=digest(dict(files=encoder_pins,compression_level=6,zlib=zlib.ZLIB_RUNTIME_VERSION,numpy=np.__version__)),
        snapshot=lambda temporary:CatalogueSnapshot(bpy,np,input_dir,temporary,working_threads=2,thread_role=role),
        capture=lambda snapshot,width:factory(snapshot,encoder=encode,stage=stage,max_contexts=32,max_pixels=2**20,tile_width=width),
        backend=cached_backend_class(),pending=DeferredPacketPublications,session=PacketCacheSession)
    devices=DeviceScope(bpy,tiny=False)
    result=dict(complete=False,errors=[],cache_acceptance=False,cross_process_cache_qualified=False)
    try:
        selection=devices.apply()
        runtime.renderer=digest(dict(files=renderer_pins,numpy=np.__version__,gpu_selection=selection))
        result=run_pilot(runtime,ExactPacketStore(output/"cache"),output,scratch,plan_index=args.plan_index)
        result["gpu_selection"]=selection
    except BaseException as error:result["errors"].append(repr(error));result["complete"]=False
    finally:
        try:result["device_cleanup"]=devices.close()
        except BaseException as error:result["errors"].append("device cleanup: "+repr(error));result["complete"]=False
        try:result["final_execution_source_bookend"]=source_bookend()
        except BaseException as error:result["errors"].append("source bookend: "+repr(error));result["complete"]=False
    result.update(source_ref=args.source_ref,source_files=pins,renderer_scope=renderer_pins,encoder_scope=encoder_pins,
        hard_job_bytes=limit,memory_startup=startup,stage_memory=stage.summary(),resident=args.resident)
    stage.close();publish(output/"NATIVE_CACHE_PILOT.json",result)
    need(result["complete"],"Native cache pilot failed; exact evidence retained")


if __name__ == "__main__":main()
