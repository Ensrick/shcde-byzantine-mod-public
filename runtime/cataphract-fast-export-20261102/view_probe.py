"""Finite hard-Job native case/facing pilot and verified warm preparation hit.

This writes partial CLY1 evidence, never a complete bank or installation. Full
runtime/quality and45-minute delivery qualification remain separate Root gates.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HELPERS = ("view_probe.py", "view_batch.py", "selective.py", "snapshot.py", "buffers.py",
           "source_refs.py", "prepared_refs.py", "material_probe.py")


def same_typed(a, b, *, matrix_type=None):
    """Exact cached-value identity, including float bits and container types."""
    import numpy as np
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return (len(a) == len(b) and all(same_typed(ka, kb, matrix_type=matrix_type)
            and same_typed(va, vb, matrix_type=matrix_type) for (ka, va), (kb, vb) in zip(a.items(), b.items())))
    if type(a) in (list, tuple):
        return len(a) == len(b) and all(same_typed(x, y, matrix_type=matrix_type) for x, y in zip(a, b))
    if isinstance(a, np.ndarray) or isinstance(a, np.generic):
        return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()
    if matrix_type is not None and type(a) is matrix_type:
        left, right = np.array(a, dtype=np.float64), np.array(b, dtype=np.float64)
        return left.shape == right.shape and left.tobytes() == right.tobytes()
    if type(a) is float:
        return struct.pack("<d", a) == struct.pack("<d", b)
    if a is None or type(a) in (str, bool, int) or isinstance(a, Path):
        return a == b
    raise TypeError("Unsupported prepared identity type: " + type(a).__name__)


def validated_preparation_hit(loader, cache_path, root, loadout, scene_identity):
    """Load one freshly validated production hit without native discovery.

    ``loader`` is the maintained source_refs.load_prepared (or its hit-only
    forwarding adapter): it freshly hashes the full dependency manifest and
    validates/decodes the existing plain typed cache. This helper does not cache
    hashes, unpack values again, or claim two-load equivalence. Both Main/scene
    samples bracket that sole loader call, including failure. A miss must reach
    the refusal factory before any discovery or cache publication can occur.
    The original two-get verified_preparation remains a qualification probe.
    """
    def refuse_discovery():
        raise RuntimeError("Production prepared cache hit required; native discovery is forbidden")

    scene = scene_identity()
    before = time.monotonic()
    try:
        prepared, receipt = loader(cache_path, root, loadout,
            discovery_context_factory=refuse_discovery)
    finally:
        if scene_identity() != scene:
            raise RuntimeError("Production prepared load changed Main/scene identity")
    seconds = time.monotonic()-before
    fields = ("sha256", "bytes", "namespace", "dependency_sha256", "dependency_manifest_sha256")
    if (type(receipt) is not dict or receipt.get("hit") is not True
            or any(key not in receipt for key in fields)):
        raise RuntimeError("One validated production prepared cache hit required")
    if type(prepared) is not dict or set(prepared) != {"refs", "donors"}:
        raise RuntimeError("Production prepared cache is not a typed references/donors pair")
    return prepared, dict(schema="cat-prepared-production-hit/1", validated_gets=1,
        cache=receipt, get_seconds=seconds, discovery_blocked=True, scene_identity_unchanged=True)


def verified_preparation(loader, cache_path, root, loadout, scene_identity):
    before = time.monotonic()
    first, initial = loader(cache_path, root, loadout)
    first_seconds = time.monotonic()-before
    scene = scene_identity()
    def refuse_discovery():
        raise RuntimeError("The second prepared get attempted native discovery/scene loading")
    before = time.monotonic()
    second, warm = loader(cache_path, root, loadout, discovery_context_factory=refuse_discovery)
    warm_seconds = time.monotonic()-before
    fields = ("sha256", "bytes", "namespace", "dependency_sha256", "dependency_manifest_sha256")
    if (any(k not in initial or k not in warm for k in fields)
            or type(initial.get("hit")) is not bool or warm.get("hit") is not True
            or any(initial[k] != warm[k] for k in fields)):
        raise RuntimeError("Second prepared get is not a matching verified cache hit")
    if not same_typed(first, second, matrix_type=loadout.sf.Matrix) or scene_identity() != scene:
        raise RuntimeError("Warm prepared values or actual Blender scene identity changed")
    return second, dict(first=initial, second=warm, first_get_seconds=first_seconds,
        warm_get_seconds=warm_seconds, cold_build_seconds=first_seconds if not initial["hit"] else None,
        same_typed_values=True, second_scene_discovery_blocked=True, scene_identity_unchanged=True)


def project_full(phase_rows, *, selected_cases, total_phases, action_count,
                 first_get_seconds, warm_get_seconds, construction_seconds, guard_seconds=0.):
    """Literal case-linear projection, explicitly not a full-workload benchmark."""
    if not phase_rows or not 1 <= selected_cases <= 74 or total_phases < 1 or action_count < 1:
        raise ValueError("Finite measured phase/workload counts required")
    mean = lambda key: sum(row[key] for row in phase_rows)/len(phase_rows)
    factor = 74/selected_cases
    seconds = (first_get_seconds + action_count*(warm_get_seconds+construction_seconds+guard_seconds)
        + total_phases*(mean("snapshot_seconds") + factor*(mean("batch_seconds")+mean("packet_write_seconds"))))
    return dict(case_count_factor=factor, full_component_contexts=74, total_phases=total_phases,
        formula="first_get + actions*(warm_get+construct+guards) + phases*(snapshot + (74/selected_cases)*(batch+packet_write))",
        estimated_seconds=seconds, estimated_minutes=seconds/60,
        projected_render_only_under45=seconds < 45*60, full_budget_qualified=False,
        limits="Case-linear selected-part estimate; unmeasured full source union, part sizes/BRDFs, six shadows, final packing/install/launch excluded")


def helper_hashes():
    return {name: hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in HELPERS}


def committed_helpers(source_ref):
    """Bind advertised worker/helper bytes to their commit before asset loading."""
    for name in HELPERS:
        path = HERE/name
        canonical = subprocess.check_output(["git", "-C", str(ROOT), "show",
            source_ref+":"+path.relative_to(ROOT).as_posix()], creationflags=subprocess.CREATE_NO_WINDOW)
        if path.read_bytes().replace(b"\r\n", b"\n") != canonical:
            raise RuntimeError("Uncommitted pilot helper differs from declared source: " + name)
    return helper_hashes()


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--cache", type=Path,
                        default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    parser.add_argument("--action", default="lance_walk")
    parser.add_argument("--phases", nargs="+", type=int, default=[96, 97])
    parser.add_argument("--cases", nargs="+", default=["horse_Bay", "horse_White"])
    parser.add_argument("--max-pixels", type=int, default=2*1024*1024)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    # No Blender, NumPy or source module import may move above this gate.
    import bpy
    import numpy as np
    from view_batch import FaceBatchCapture
    from source_refs import load_prepared
    out, scratch = args.out.resolve(), args.scratch.resolve()
    if not out.is_relative_to((ROOT/"_work").resolve()):
        raise ValueError("Partial numeric/packet evidence must stay in owned project work")
    if not scratch.is_relative_to((ROOT/"_work/cataphract-full-variants-20261028").resolve()):
        raise ValueError("Native scratch must stay in the original permitted work root")
    if not args.cache.resolve().is_relative_to((ROOT/"_work/cataphract-fast-export-20261102").resolve()):
        raise ValueError("Prepared cache writes must stay in the owned fast-export work root")
    if (not re.fullmatch("[0-9a-f]{40}", args.source_ref)
            or not 1 <= len(args.phases) <= 4 or len(set(args.phases)) != len(args.phases)
            or not 1 <= len(args.cases) <= 10 or len(set(args.cases)) != len(args.cases)
            or any(not re.fullmatch("[A-Za-z0-9_]+", key) for key in args.cases)):
        raise ValueError("Explicit committed source and finite distinct native phase/case selection required")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Retain previous pilot output; choose an empty owned directory")
    loadout = sys.modules["loadout"]
    if Path(loadout.__file__).resolve() != (ROOT/"art/cataphract/production/full_variants_20261028/loadout.py").resolve():
        raise RuntimeError("Actual registered native loadout module required")
    source_files = committed_helpers(args.source_ref)
    catalog = json.loads((ROOT/"art/cataphract/production/full_variants_20261028/inputs.json").read_text(encoding="utf-8"))
    item = next(x for x in catalog["actions"] if x["action"] == args.action)
    if any(not 0 <= p < item["phases"] for p in args.phases):
        raise ValueError("Phase outside frozen source action")
    began = time.monotonic()
    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    prepared, preparation = verified_preparation(load_prepared, args.cache, ROOT, loadout, identity)
    construct_start = time.monotonic()
    capture = FaceBatchCapture(item, scratch, selected=args.cases, faces=range(8),
                               max_pixels=args.max_pixels, prepared=prepared)
    constructed = time.monotonic()
    guard_before = capture.verify()
    guarded = time.monotonic()
    packets, phase_rows = [], []
    for phase in args.phases:
        start = time.monotonic()
        capture.snapshot(item["frames"][phase])
        snapshotted = time.monotonic()
        before_calls = capture.diagnostics()["render_calls"]
        rendered = capture.batch_faces()
        batched = time.monotonic()
        if set(rendered) != {(case, face) for case in args.cases for face in range(8)}:
            raise RuntimeError("Actual packet coverage differs from every requested facing")
        numpy_bytes = sum(a.nbytes for _, _, arrays in rendered.values() for a in arrays)
        encoded_bytes = sum(len(packet) for packet, _, _ in rendered.values())
        for (case, face), (packet, info, _) in sorted(rendered.items()):
            filename = args.action+"_p"+str(phase)+"_f"+str(face)+"_"+case+".cly"
            with (out/filename).open("xb") as stream:
                stream.write(packet)
            packets.append(dict(file=filename, action=args.action, phase=phase, face=face,
                part=case, bytes=len(packet), sha256=hashlib.sha256(packet).hexdigest(), info=info))
        diag = capture.diagnostics()
        phase_rows.append(dict(phase=phase, source_frame=item["frames"][phase],
            seconds=time.monotonic()-start,
            snapshot_seconds=snapshotted-start, batch_seconds=batched-snapshotted,
            packet_write_seconds=time.monotonic()-batched, numpy_returned_bytes=numpy_bytes,
            encoded_bytes=encoded_bytes, actual_render_calls=diag["render_calls"]-before_calls,
            maximum_reader_numpy_bound_bytes=max(x["width"]*x["height"]*44 for x in diag["last_batches"]),
            reader_bound_excludes="Blender images, renderer/GPU, original actor and allocator; supervisor owns real Job/host measurements"))
        # Keep only bounded numeric info rows (at most4*10*8); release all pixels.
        rendered.clear()
        del packet, info, _
    guard_start = time.monotonic()
    guard_end = capture.verify()
    guard_end_seconds = time.monotonic()-guard_start
    if helper_hashes() != source_files:
        raise RuntimeError("Executed pilot helper bytes changed")
    canvas = capture.native_cfg["canvas"]
    projection = project_full(phase_rows, selected_cases=len(args.cases),
        total_phases=sum(x["phases"] for x in catalog["actions"]), action_count=len(catalog["actions"]),
        first_get_seconds=preparation["first_get_seconds"], warm_get_seconds=preparation["warm_get_seconds"],
        construction_seconds=constructed-construct_start,
        guard_seconds=guarded-constructed+guard_end_seconds)
    result = dict(schema="cat-fast-native-view-probe/1", directory=str(out), source_ref=args.source_ref,
        source_files=source_files, preparation=preparation, constructor_prepared_source="Second verified cache HIT data",
        scenarios=[dict(action=args.action, phases=args.phases, width=canvas["width"], height=canvas["height"],
                        groundY=canvas["height"]-canvas["pivot_px"][1])],
        selected_cases=args.cases, facings=list(range(8)), source_guard_before=guard_before,
        source_guard=guard_end, packets=packets, phase_seconds=phase_rows,
        construction_seconds=constructed-construct_start, total_seconds=time.monotonic()-began,
        source_guard_before_seconds=guarded-constructed, source_guard_end_seconds=guard_end_seconds,
        settings=dict(samples=capture.s.cycles.samples, supersampling=2, threads=capture.s.render.threads),
        diagnostics=capture.diagnostics(), full_projection=projection,
        complete_bank=False, installed=False, native_pixel_precision_qualified=False, full_budget_qualified=False)
    (out/"MANIFEST.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(dict(manifest=str(out/"MANIFEST.json"), packets=len(packets),
        phases=phase_rows, projection=projection)), flush=True)


if __name__ == "__main__":
    main()
