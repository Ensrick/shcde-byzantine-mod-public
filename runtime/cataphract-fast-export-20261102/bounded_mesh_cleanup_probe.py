"""Root-only tiny native cleanup gate:33 triangle copies, no actor or render.

Maximum512MiB whole-Job cap and30s OUTER deadline include Blender startup.
The worker also bounds its entire synthetic fixture to15s. Failure to fit is a
blocker, never authorization to widen the cap. The active heavy HOLD is obeyed.
"""
import argparse
import ast
import json
import os
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace as NS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
MAX_JOB_BYTES = 512*2**20
MAX_REPORT_BYTES = 256*2**10


def need(value, message):
    if not value: raise RuntimeError(message)


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Tiny cleanup report exceeds256KiB")
    temporary = path.with_suffix(".pending")
    with temporary.open("wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)


def pool_methods():
    """Bind exact maintained methods without importing the full actor frontend.

    This harness has synthetic capture roots; native Main/RNA and the actual
    FanoutArena/close lease/retirement helper are exercised without emulation.
    The source containing these two methods is pinned before START.
    """
    path = HERE/"hybrid_batch.py"
    tree = ast.parse(path.read_text(encoding="utf8"))
    pool = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "_Pool")
    names = ("_own", "_protected_geometry")
    selected = [node for node in pool.body if isinstance(node, ast.FunctionDef) and node.name in names]
    need(tuple(node.name for node in selected) == names, "Maintained pool ownership methods changed")
    namespace = {}
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(path), "exec"), namespace)
    return namespace


def state(bpy):
    return {kind: sorted((int(value.as_pointer()), int(value.session_uid), value.name, int(value.users))
        for value in getattr(bpy.data, kind)) for kind in
        ("objects", "meshes", "materials", "images", "collections", "scenes", "lights", "cameras")}


def mesh_state(mesh):
    return dict(pointer=int(mesh.as_pointer()), uid=int(mesh.session_uid), name=mesh.name, users=int(mesh.users),
        vertices=[list(vertex.co) for vertex in mesh.vertices],
        polygons=[list(face.vertices) for face in mesh.polygons])


def run_fixture(bpy, *, record=None):
    from bounded_mesh_cleanup import MeshCleanupError
    from full_catalogue_probe import CaptureCloseLease
    from pose_fanout import FanoutArena
    began, factory = time.monotonic(), state(bpy)
    deadline = began+15.
    result = dict(schema="cat-tiny-bounded-mesh-cleanup/1", complete=False, errors=[], cleanup_errors=[], cases=[],
        synthetic_capture_roots=True, maintained_pool_methods_ast_bound=True, source_assets_loaded=False,
        render_calls=0, gpu_queries=0, native_actor_cleanup_qualified=False, desktop_responsiveness_qualified=False)
    owned_objects, owned_sources, arena, lease = {}, {}, None, None

    def emit(case, receipt):
        need(time.monotonic() < deadline, "Tiny fixture15s deadline reached")
        if record is not None: record(dict(case=case, cleanup=receipt))

    def add_source(name):
        mesh = bpy.data.meshes.new(name)
        owned_sources[int(mesh.as_pointer())] = mesh
        mesh.from_pydata([(0., 0., 0.), (1., 0., 0.), (0., 1., 0.)], [], [(0, 1, 2)])
        return mesh

    try:
        source, borrowed, foreign = (add_source("CAT_Cleanup_"+name) for name in ("Source", "Borrowed", "Foreign"))
        source_object = bpy.data.objects.new("CAT_Cleanup_Source_Object", source)
        owned_objects[int(source_object.as_pointer())] = source_object
        roots = [mesh_state(mesh) for mesh in (source, borrowed, foreign)]
        methods = pool_methods()
        cap = NS(_owned={kind: {} for kind in ("objects", "meshes", "lights", "collections")},
            _protected={kind: {int(value.as_pointer()) for value in getattr(bpy.data, kind)}
                for kind in ("objects", "meshes", "lights", "collections")},
            _parking=None, sources={"source": source_object}, clones={}, close_calls=0,
            render_catalog=NS(borrowed_ids=lambda: dict(meshes={int(borrowed.as_pointer())}, objects=set())))
        cap._own = methods["_own"].__get__(cap)
        cap._protected_geometry = methods["_protected_geometry"].__get__(cap)
        def source_close():
            need(not cap._owned["meshes"], "Synthetic source retains borrower IDs")
            cap.close_calls += 1
            return dict(complete=True)
        cap.close = source_close
        for mode in ("clean", "cancel", "foreign_owner"):
            arena = FanoutArena(cap, bpy, None, NS(), "a"*64)
            lease = CaptureCloseLease(cap); lease.attach(arena)
            for index in range(33):
                mesh = arena.own_copy(source)
                (arena.references if index < 17 else arena.cohorts)[str(index)] = mesh
            arena.reference_endpoint = NS(meshes=dict(arena.references))
            arena.reference_sender = arena.reference_receiver = object()
            arena.clients = {"client": NS(meshes=dict(arena.cohorts))}
            holder = None
            case = dict(mode=mode, complete=False)
            result["cases"].append(case)
            def checkpoint(receipt):
                nonlocal holder
                emit(mode, receipt)
                if receipt["stage"] == "after_chunk" and receipt["removed_meshes"] == 16:
                    if mode == "cancel": return False
                    if mode == "foreign_owner":
                        pending = next(iter(arena.owned.values()))
                        holder = bpy.data.objects.new("CAT_Cleanup_Foreign_Holder", pending)
                        owned_objects[int(holder.as_pointer())] = holder
                return True
            arena.cleanup_checkpoint, arena.cleanup_deadline = checkpoint, deadline
            if mode == "clean":
                case["cleanup"] = lease.release()
                need(case["cleanup"]["ownership_censuses"] == 4, "Tiny cleanup census count changed")
            else:
                try:
                    lease.release()
                except MeshCleanupError as error:
                    case["interrupted"] = error.receipt
                else:
                    raise RuntimeError("Tiny negative cleanup failed to refuse")
                need(case["interrupted"]["removed_meshes"] == 16 and len(arena.owned) == 17
                    and not arena.closed and len(arena.references) == 1 and len(arena.cohorts) == 16,
                    "Tiny partial cleanup ledger differs")
                try: cap.close()
                except RuntimeError as error:
                    need("cleanup deferred" in str(error), "Unexpected source-close error")
                    case["source_close_refused"] = True
                else: raise RuntimeError("Partial cleanup released source-close lease")
                if holder is not None:
                    hp = int(holder.as_pointer())
                    need(holder.users == 0 and holder.library is None, "Fixture holder gained foreign users")
                    bpy.data.objects.remove(holder, do_unlink=False)
                    owned_objects.pop(hp)
                arena.cleanup_checkpoint = lambda receipt: emit(mode+"_retry", receipt)
                case["retry"] = lease.release()
                need(case["retry"]["removed_meshes"] == 17, "Tiny retry count differs")
            need(arena.closed and not arena.owned and not arena.identities and not arena.unregistered
                and not arena.references and not arena.cohorts and not arena.clients
                and arena.reference_endpoint is None and arena.reference_sender is None
                and arena.reference_receiver is None and arena.close().get("already_closed") is True,
                "Tiny cleanup retained native/Python roots")
            need([mesh_state(mesh) for mesh in (source, borrowed, foreign)] == roots,
                "Protected/borrowed/foreign synthetic source changed")
            cap.close()
            case["complete"] = True
            arena = lease = None
        result["source_close_calls"] = cap.close_calls
    except BaseException as error:
        result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-8192:]
    finally:
        if arena is not None and not arena.closed:
            result["cleanup_errors"].append("Unresolved borrower; synthetic source roots preserved until owned process exit")
            result["partial_cleanup"] = arena.cleanup_receipt
        else:
            try:
                for p, ob in tuple(owned_objects.items()):
                    need(int(ob.as_pointer()) == p and ob.users == 0 and ob.library is None,
                        "Fixture object ownership changed")
                    bpy.data.objects.remove(ob, do_unlink=False)
                    owned_objects.pop(p)
                for p, mesh in tuple(owned_sources.items()):
                    need(int(mesh.as_pointer()) == p and mesh.users == 0 and mesh.library is None
                        and not mesh.use_fake_user and not mesh.use_extra_user, "Fixture source ownership changed")
                    bpy.data.meshes.remove(mesh, do_unlink=False)
                    owned_sources.pop(p)
                result["factory_main_exact"] = state(bpy) == factory
                need(result["factory_main_exact"], "Factory Main changed after tiny cleanup")
            except BaseException as error: result["cleanup_errors"].append(repr(error))
        result["seconds"] = time.monotonic()-began
        result["complete"] = bool(len(result["cases"]) == 3 and all(row["complete"] for row in result["cases"])
            and not result["errors"] and not result["cleanup_errors"] and result.get("factory_main_exact"))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--start-token", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    from resource_safety import require_released_hold
    require_released_hold()
    from hybrid_batch_probe import pin_sources, current_memory_sampler
    from assembly_probe import await_budget
    names = ("bounded_mesh_cleanup_probe.py", "bounded_mesh_cleanup.py", "mesh_ownership_probe.py",
        "pose_fanout.py", "pose_mesh_fields.py", "pose_update_channel.py", "full_catalogue_probe.py",
        "hybrid_batch.py", "hybrid_batch_probe.py", "assembly_probe.py", "material_probe.py", "resource_safety.py",
        "work_envelope.py")
    paths = [HERE/name for name in names]
    paths += [HERE.parent/"cataphract-export-speed-20261029/system_probe.py",
        HERE.parent/"cataphract-low-memory-pilot-20261029/supervise.py"]
    pins = pin_sources(args.source_ref, paths=paths)
    budget = await_budget(args.start_token)
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Tiny cleanup requires at most512MiB hard Job")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Tiny cleanup actual Job differs from START")
    out, work = args.out.resolve(), (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work), "Owned tiny cleanup output required")
    out.mkdir(parents=True, exist_ok=True)
    need(not any(out.iterdir()), "Preserve existing tiny cleanup evidence")
    import bpy
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527"
        and not bpy.data.filepath, "Pinned factory-startup background Blender4.4.0 required")
    rows = []
    def record(row):
        need(len(rows) < 64, "Tiny cleanup checkpoint count exceeded")
        rows.append(dict(**row, memory=sample()))
        publish(out/"CLEANUP_PARTIAL.json", dict(rows=rows))
    result = run_fixture(bpy, record=record)
    try:
        need(pin_sources(args.source_ref, paths=paths) == pins, "Tiny cleanup source bookend changed")
    except BaseException as error:
        result["errors"].append(repr(error)); result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget,
        memory_startup=startup, memory_final=sample(), checkpoint_count=len(rows))
    publish(out/"CLEANUP.json", result)
    need(result["complete"], "Tiny native cleanup incomplete; bounded evidence preserved")


if __name__ == "__main__": main()
