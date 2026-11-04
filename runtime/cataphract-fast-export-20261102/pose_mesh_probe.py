"""Asset-free CPU native numeric Mesh A/B/A gate; Root launches only.

Four explicitly owned tiny meshes, no Scene/render/GPU/archive. Source native
setters generate expected poses independently; the target receives numeric wire
deltas and exact typed native readback. Factory Main and sources stay protected.
"""
import argparse
import io
import json
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[1]
MAX_JOB_BYTES = 2*2**30
MAX_REPORT_BYTES = 2*2**20


def need(value, message):
    if not value: raise RuntimeError(message)


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Native Mesh report exceeds2MiB")
    pending = path.with_suffix(path.suffix+".pending")
    with pending.open("xb") as stream:
        stream.write(raw); stream.flush()
    pending.replace(path)


def configure(mesh, np):
    mesh.from_pydata([(0., 0., 0.), (1., 0., 0.), (1., 1., 0.), (0., 1., 0.)], [], [(0, 1, 2, 3)])
    mesh.polygons.foreach_set("use_smooth", np.asarray([True], np.bool_))
    mesh.uv_layers.new(name="UVMap")
    mesh.attributes.new("CAT_Native_Coord_123456789", "FLOAT_VECTOR", "POINT")
    mesh.attributes.new("CAT_Float", "FLOAT", "POINT")
    mesh.attributes.new("CAT_Int", "INT", "FACE")
    mesh.attributes.new("CAT_Bool", "BOOLEAN", "EDGE")
    mesh.color_attributes.new(name="CAT_Byte", type="BYTE_COLOR", domain="CORNER")
    mesh.color_attributes.new(name="CAT_Float_Color", type="FLOAT_COLOR", domain="CORNER")
    mesh.color_attributes.active_color_index = 1
    mesh.color_attributes.render_color_index = 0
    set_pose({"auto": mesh}, "A", np)


def set_pose(meshes, state, np):
    """Actual independent native source setters, never the receiving endpoint."""
    need(state in ("A", "B"), "Explicit synthetic pose required")
    alternate = state == "B"
    positions = np.array([(0., 0., .125 if alternate else 0.), (1., 0., 0.),
        (1., 1., -.0625 if alternate else 0.), (0., 1., 0.)], np.float32)
    for key, mesh in meshes.items():
        mesh.vertices.foreach_set("co", positions.reshape(-1))
        uv = np.array([(0.125 if alternate else 0., 0.), (1., 0.), (1., 1.), (0., 1.)], np.float32)
        mesh.uv_layers["UVMap"].data.foreach_set("uv", uv.reshape(-1))
        mesh.attributes["CAT_Native_Coord_123456789"].data.foreach_set("vector",
            (positions+np.float32(.25 if alternate else .125)).reshape(-1))
        mesh.attributes["CAT_Float"].data.foreach_set("value", np.full(4, .625 if alternate else .375, np.float32))
        mesh.attributes["CAT_Int"].data.foreach_set("value", np.array([17 if alternate else 11], np.int32))
        mesh.attributes["CAT_Bool"].data.foreach_set("value", np.full(len(mesh.edges), alternate, np.bool_))
        color = np.array((205, 77, 19, 255) if alternate else (17, 33, 91, 255), np.float32)/np.float32(255)
        mesh.color_attributes["CAT_Byte"].data.foreach_set("color_srgb", np.tile(color, (4, 1)).reshape(-1))
        mesh.color_attributes["CAT_Float_Color"].data.foreach_set("color",
            np.tile(np.asarray((.2, .3, .4, 1.) if alternate else (.1, .7, .6, 1.), np.float32), (4, 1)).reshape(-1))
        mesh.normals_split_custom_set([(0.3, -0.1, 0.95) if alternate else (0.1, 0.2, 0.97)]*4)
        if key == "fixed":
            mesh.texspace_location = (.125 if alternate else 0., .25, -.125)
            mesh.texspace_size = (1.25 if alternate else 1., 1.5, .75)
        mesh.update(); mesh.calc_loop_triangles()


def wire_roundtrip(delta):
    from pose_update_channel import read_delta, write_delta
    wire = io.BytesIO(); write_delta(wire, delta)
    need(wire.tell() <= 2**20, "Tiny native fixture delta exceeds1MiB")
    size = wire.tell(); wire.seek(0)
    restored = read_delta(wire)
    need(restored == delta and wire.tell() == size, "Actual native delta wire roundtrip differs")
    return restored, size


def run_native(bpy, np, stage):
    import frozen_pose as native
    from pose_mesh_fields import MeshFieldEndpoint
    from pose_update_channel import PoseSender
    owner = None
    result = dict(complete=False, errors=[], cleanup_errors=[], poses=[], renders=0,
        source_assets_used=False, native_api_only=True, complete_bank=False,
        quality_equivalence_verified=False, installed=False)
    source, target = {}, {}
    source_expected = None
    began = time.monotonic()
    try:
        owner = native._Owner(bpy)
        stage("before_native_mesh_fixture")
        source["auto"] = owner.add("meshes", bpy.data.meshes.new("CAT_Lease_Source_Auto"))
        configure(source["auto"], np)
        source["fixed"] = owner.add("meshes", source["auto"].copy())
        source["fixed"].use_auto_texspace = False
        set_pose(source, "A", np)
        for key, mesh in source.items(): target[key] = owner.add("meshes", mesh.copy())

        def witness(meshes): return {key: native._mesh(mesh, np) for key, mesh in meshes.items()}
        def owned(mapping):
            owner.preflight()
            need(all(owner.owned["meshes"].get(native.pointer(mesh)) is mesh
                and mesh.users == 0 and mesh.library is None
                and not mesh.use_fake_user and not mesh.use_extra_user for mesh in mapping.values()),
                "Tiny endpoint Mesh acquired undeclared users/identity")
            return True
        def target_guard(mapping):
            owned(mapping)
            need(source_expected is not None and witness(source) == source_expected,
                "Native target transaction changed its independent current source")
            return True

        roots = native._file_sha(Path(__file__))  # Fixture semantics, same for both endpoints.
        source_expected = witness(source)
        reader = MeshFieldEndpoint(source, validate=owned, roots=roots)
        endpoint = MeshFieldEndpoint(target, validate=target_guard, roots=roots, writable=True)
        first = reader.frame()
        need(endpoint.frame().digest == first.digest, "Actual native Mesh.copy changed initial typed fields")
        sender, receiver = PoseSender(first), endpoint.receiver(first)
        result["inventory"] = dict(meshes=4, fields=len(first.specs), frame_bytes=sum(s.bytes for s in first.specs),
            frame_peak_bound=endpoint.frame_peak_bound, read_workspace_bytes=endpoint.read_workspace_bytes,
            receiver_transaction_cap=receiver.limit, domains=sorted({s.domain for s in first.specs}),
            native_types=sorted({s.native_type for s in first.specs}))
        for state in ("B", "A"):
            stage("before_native_mesh_pose", state=state)
            set_pose(source, state, np)
            source_expected = witness(source)
            frame = reader.frame()
            if state == "A": need(frame.digest == first.digest, "Independent native A source did not recover exactly")
            delta, wire_bytes = wire_roundtrip(sender.prepare(frame, "synthetic/"+state))
            started = time.monotonic()
            ack = endpoint.apply(receiver, delta, bpy=bpy)
            sender.acknowledge(ack["sequence"], ack["observed_digest"])
            need(endpoint.frame().digest == frame.digest and witness(target) == source_expected,
                "Native typed transaction or maintained full Mesh witness differs")
            need(witness(source) == source_expected, "Native Mesh source bookend differs")
            result["poses"].append(dict(state=state, complete=True, seconds=time.monotonic()-started,
                sequence=ack["sequence"], changed_fields=len(delta.changes), delta_bytes=delta.bytes,
                wire_bytes=wire_bytes, observed_digest=ack["observed_digest"],
                native_fields_exact=True, source_fields_exact=True))
            stage("after_native_mesh_pose", state=state, changed_fields=len(delta.changes))
        before_writes = endpoint.profile["native_writes"]
        holder = owner.add("objects", bpy.data.objects.new("CAT_Lease_Undeclared_Borrow", target["auto"]))
        need(holder.users == 0 and target["auto"].users == 1, "Actual native borrower must create one counted Mesh user")
        forbidden = sender.prepare(first, "synthetic/forbidden_borrow")
        try: endpoint.apply(receiver, forbidden, bpy=bpy)
        except RuntimeError as error: result["foreign_user_refusal"] = dict(complete=True, reason=str(error))
        else: raise RuntimeError("Native endpoint accepted an undeclared Object.data borrower")
        need(endpoint.profile["native_writes"] == before_writes and receiver.sequence == 2 and sender.pending is not None,
            "Native ownership refusal wrote or acknowledged a field")
        sender.abort()
        result["guard_profile"] = dict(endpoint.profile)
        result["complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-32768:]
    finally:
        if owner is not None:
            try: result["cleanup"] = owner.close()
            except BaseException as error: result["cleanup_errors"].append(repr(error))
        else: result["cleanup"] = dict(complete=False, reason="Owner entry refused before native allocations")
        result["seconds"] = time.monotonic()-began
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("start-token", "out"): parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    from hybrid_batch_probe import pin_sources, current_memory_sampler, StageLog, source_paths
    from assembly_probe import await_budget
    paths = source_paths()+[HERE/name for name in ("pose_mesh_probe.py", "pose_mesh_fields.py", "pose_update_channel.py",
        "frozen_pose.py", "frozen_shader_fields.py", "variant_field_probe.py")]
    pins = pin_sources(args.source_ref, paths=paths)
    limit = await_budget(args.start_token)
    need(type(limit) is int and 0 < limit <= MAX_JOB_BYTES, "Native Mesh API requires unchanged hard2GiB Job")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == limit, "Native Mesh actual hard Job differs from START")
    out = args.out.resolve(); work = (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work), "Explicit owned numeric fixture output required")
    out.mkdir(parents=True, exist_ok=True)
    need(not any(out.iterdir()), "Preserve previous native Mesh evidence")
    import bpy
    import numpy as np
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
        "Pinned background Blender4.4.0 required")
    stage = StageLog(out/"stages.jsonl", sample)
    result = run_native(bpy, np, stage)
    try:
        loaded = [Path(m.__file__).resolve() for m in tuple(sys.modules.values())
            if isinstance(getattr(m, "__file__", None), str) and Path(m.__file__).suffix == ".py"
            and Path(m.__file__).resolve().is_relative_to(ROOT)]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        need(pin_sources(args.source_ref, paths=[ROOT/name for name in pins]) == pins, "Native Mesh executed source changed")
    except BaseException as error: result["errors"].append("source bookend: "+repr(error))
    result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=limit,
        memory_startup=startup, stage_memory=stage.summary())
    result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
    stage.close()
    publish(out/"NATIVE_POSE_MESH.json", result)
    need(result["complete"], "Native Mesh API gate failed; exact evidence retained")


if __name__ == "__main__": main()
