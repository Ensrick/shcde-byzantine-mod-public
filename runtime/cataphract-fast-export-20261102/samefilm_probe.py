"""Finite original/new batch comparison on one identical selected snapshot.

Same film coordinates and seed isolate transport from Monte Carlo relocation.
This does not qualify selected preparation against the full original assembly.
No asset or array import precedes the supervisor's hard-Job handshake.
"""
import argparse
import hashlib
import inspect
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / "art/cataphract/production/full_variants_20261028"


def original_tiled(capture):
    matches = [cls for cls in type(capture).__mro__ if cls.__name__ == "TiledCapture"]
    if len(matches) != 1 or Path(inspect.getfile(matches[0])).resolve() != FROZEN / "tiled_capture.py":
        raise RuntimeError("Actual frozen TiledCapture class is required")
    return matches[0]


def matched_plan(capture):
    """Use the original keys order for depth offsets and identical shelf ties."""
    from view_batch import plan_batches
    entries = list(capture.entry_views)
    if len({face for _, face in capture.entry_views.values()}) != 1:
        raise ValueError("Exactly one common native facing required")
    boxes = capture._boxes(entries)
    plans = plan_batches(boxes, width=1536, max_pixels=capture.max_pixels)
    if len(plans) != 1:
        raise ValueError("The finite same-film control must fit exactly one render group")
    plan = plans[0]
    # Frozen batch computes packing with the same sort but depth offsets in
    # requested order. Feed its keys in that sort so both offsets are identical.
    return plan, [entry for entry, _, _ in plan.placements]


def render_state(capture):
    def matrix(value):
        return [[float(x) for x in row] for row in value]
    def obj(value):
        return dict(matrix=matrix(value.matrix_world), hide_render=bool(value.hide_render),
                    visible_camera=bool(value.visible_camera), pass_index=int(value.pass_index))
    camera, scene = capture.cam.cam, capture.s
    return dict(tiles={key: {name: obj(o) for name, o in sorted(group.items())}
                       for key, group in sorted(capture.tiles.items())},
        lights={key: [dict(matrix=matrix(o.matrix_world), hide_render=bool(o.hide_render),
                          energy=float(o.data.energy), type=o.data.type) for o in lights]
                for key, lights in sorted(capture.tile_lights.items())},
        source_lights=[bool(o.hide_render) for o in capture.source_lights],
        camera=dict(matrix=matrix(camera.matrix_world), ortho_scale=float(camera.data.ortho_scale),
                    clip_start=float(camera.data.clip_start), clip_end=float(camera.data.clip_end)),
        film=dict(width=int(scene.render.resolution_x), height=int(scene.render.resolution_y),
                  percentage=int(scene.render.resolution_percentage), border=bool(scene.render.use_border),
                  crop=bool(scene.render.use_crop_to_border)),
        sampling=dict(samples=int(scene.cycles.samples), seed=int(scene.cycles.seed),
                      animated_seed=bool(scene.cycles.use_animated_seed),
                      adaptive=bool(scene.cycles.use_adaptive_sampling),
                      denoise=bool(scene.cycles.use_denoising),
                      filter_width=float(scene.cycles.filter_width), device=scene.cycles.device))


def array_comparison(old, new):
    import numpy as np
    if len(old) != 3 or len(new) != 3 or any(a.shape != b.shape for a, b in zip(old, new)):
        raise ValueError("Same-film crop array shapes must match")
    rgba, depth, team = old
    other, zother, tother = new
    covered = (rgba[:, :, 3] > 0) | (other[:, :, 3] > 0)
    common = (rgba[:, :, 3] > 0) & (other[:, :, 3] > 0)
    def stats(values):
        values = np.asarray(values)
        return dict(n=int(values.size), changed=int(np.count_nonzero(values)),
                    maximum=float(values.max()) if values.size else 0.,
                    mean=float(values.mean(dtype=np.float64)) if values.size else 0.)
    # Match the actual CLY1 encoder's float32 multiplication before rounding.
    mm = lambda z: np.rint(z[common].astype(np.float32)*1000).clip(0, 65534).astype(np.int32)
    return dict(occupancy_changes=int(np.count_nonzero((rgba[:, :, 3] > 0) != (other[:, :, 3] > 0))),
        alpha=stats(np.abs(rgba[:, :, 3]-other[:, :, 3])[covered]),
        team=stats(np.abs(team-tother)[covered]),
        rgb=stats(np.abs(rgba[:, :, :3]-other[:, :, :3])[covered]),
        depth_metres=stats(np.abs(depth[common]-zother[common])),
        depth_native_mm=stats(np.abs(mm(depth)-mm(zother))))


def geometry_receipt(capture):
    """Actual selected snapshot identity; no assertion of original assembly."""
    import numpy as np
    rows = {}
    for name in sorted(capture.points):
        points = np.asarray(capture.points[name], dtype="<f8")
        triangles = np.asarray(capture.triangles[name], dtype="<i4")
        rows[name] = dict(vertices=len(points), triangles=len(triangles),
            world_points_sha256=hashlib.sha256(points.tobytes()).hexdigest(),
            triangles_sha256=hashlib.sha256(triangles.tobytes()).hexdigest(),
            matrix=[[float(x) for x in row] for row in capture.matrices[name]])
    return rows


def pin_self(source_ref):
    canonical = subprocess.check_output(["git", "-C", str(ROOT), "show", source_ref+":"+
        Path(__file__).resolve().relative_to(ROOT).as_posix()], creationflags=subprocess.CREATE_NO_WINDOW)
    data = Path(__file__).read_bytes()
    if data.replace(b"\r\n", b"\n") != canonical:
        raise RuntimeError("Same-film worker differs from declared committed source")
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--cache", type=Path,
                        default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    parser.add_argument("--phases", nargs="+", type=int, default=[96, 97])
    parser.add_argument("--face", type=int, choices=range(8), default=0)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    import bpy
    import numpy as np
    from view_batch import FaceBatchCapture
    from source_refs import load_prepared
    from view_probe import committed_helpers, helper_hashes, verified_preparation
    out, scratch, cache = args.out.resolve(), args.scratch.resolve(), args.cache.resolve()
    work = (ROOT/"_work").resolve()
    native_work = (work/"cataphract-full-variants-20261028").resolve()
    if (out == work or not out.is_relative_to(work) or scratch == native_work
            or not scratch.is_relative_to(native_work) or out == scratch
            or out.is_relative_to(scratch) or scratch.is_relative_to(out)
            or not cache.is_relative_to(work/"cataphract-fast-export-20261102")):
        raise ValueError("Separate owned numeric output/native scratch and prepared cache required")
    if (not re.fullmatch("[0-9a-f]{40}", args.source_ref) or not 1 <= len(args.phases) <= 2
            or len(set(args.phases)) != len(args.phases) or any(p not in (96, 97) for p in args.phases)):
        raise ValueError("Explicit committed source and finite retained reference phases required")
    for path in (out, scratch):
        if path.exists() and any(path.iterdir()):
            raise ValueError("Retain prior evidence; use empty owned output and scratch")
        path.mkdir(parents=True, exist_ok=True)
    worker_sha, helpers = pin_self(args.source_ref), committed_helpers(args.source_ref)
    loadout = sys.modules["loadout"]
    if Path(loadout.__file__).resolve() != FROZEN/"loadout.py":
        raise RuntimeError("Actual native loadout module required")
    began = time.monotonic()
    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    prepared, preparation = verified_preparation(load_prepared, cache, ROOT, loadout, identity)
    item = next(x for x in json.loads((FROZEN/"inputs.json").read_text(encoding="utf-8"))["actions"]
                if x["action"] == "lance_walk")
    capture = FaceBatchCapture(item, scratch, selected=["horse_Bay", "horse_White"],
                               faces=(args.face,), prepared=prepared)
    frozen = original_tiled(capture)
    frozen_bytes = (FROZEN/"tiled_capture.py").read_bytes()
    frozen_committed = subprocess.check_output(["git", "-C", str(ROOT), "show", args.source_ref+
        ":art/cataphract/production/full_variants_20261028/tiled_capture.py"],
        creationflags=subprocess.CREATE_NO_WINDOW)
    if frozen_bytes.replace(b"\r\n", b"\n") != frozen_committed:
        raise RuntimeError("Frozen batch differs from declared committed source")
    frozen_file_sha = hashlib.sha256(frozen_bytes).hexdigest()
    guard_before = capture.verify()
    constructed = time.monotonic()
    rows = []
    for phase in args.phases:
        start = time.monotonic()
        capture.snapshot(item["frames"][phase])
        geometry = geometry_receipt(capture)
        plan, keys = matched_plan(capture)
        snapshotted = time.monotonic()
        old = frozen.batch(capture, keys, args.face)
        old_time, old_state = time.monotonic(), render_state(capture)
        capture.assert_render_isolation()
        new = capture.batch_faces([(capture.entry_views[k]) for k in keys])
        new_time, new_state = time.monotonic(), render_state(capture)
        capture.assert_render_isolation()
        if geometry_receipt(capture) != geometry:
            raise RuntimeError("Selected staged snapshot changed across control renders")
        comparisons, packets = [], []
        for entry in keys:
            case, face = capture.entry_views[entry]
            op, oi, oa = old[entry]
            npacket, ni, na = new[case, face]
            if oi["x"] != ni["x"] or oi["y"] != ni["y"] or oi["width"] != ni["width"] or oi["height"] != ni["height"]:
                extent_equal = False
            else:
                extent_equal = True
            comparisons.append(dict(case=case, facing=face, extent_equal=extent_equal,
                packet_byte_equal=op == npacket, arrays=array_comparison(oa, na)))
            for label, packet, info, arrays in (("original", op, oi, oa), ("candidate", npacket, ni, na)):
                filename=f"{label}_p{phase}_f{face}_{case}"
                (out/(filename+".cly")).write_bytes(packet)
                np.savez_compressed(out/(filename+".npz"), rgba=arrays[0], depth=arrays[1], team=arrays[2],
                                    origin=np.array([info["x"], info["y"]], np.int32))
                packets.append(dict(file=filename+".cly", bytes=len(packet),
                                    sha256=hashlib.sha256(packet).hexdigest(), info=info))
        rows.append(dict(phase=phase, source_frame=item["frames"][phase], geometry=geometry,
            plan=dict(width=plan.width, height=plan.height, placements=list(plan.placements)),
            state_equal=old_state == new_state, original_state=old_state, candidate_state=new_state,
            snapshot_seconds=snapshotted-start, original_seconds=old_time-snapshotted,
            candidate_seconds=new_time-old_time, evidence_seconds=time.monotonic()-new_time,
            comparisons=comparisons, packets=packets))
        old.clear(); new.clear()
        del op, oi, oa, npacket, ni, na, arrays, packet, info
    guard_after = capture.verify()
    if (pin_self(args.source_ref) != worker_sha or helper_hashes() != helpers
            or hashlib.sha256((FROZEN/"tiled_capture.py").read_bytes()).hexdigest() != frozen_file_sha):
        raise RuntimeError("Executed source bytes changed")
    result = dict(schema="cat-fast-samefilm-control/1", source_ref=args.source_ref,
        worker_sha256=worker_sha, helpers=helpers, frozen_batch_file_sha256=frozen_file_sha,
        frozen_batch_function_sha256=hashlib.sha256(inspect.getsource(frozen.batch).encode()).hexdigest(),
        preparation=preparation, source_guard_before=guard_before, source_guard=guard_after,
        construction_seconds=constructed-began, total_seconds=time.monotonic()-began, phases=rows,
        native_pixel_qualified=False, full_assembly_qualified=False, full_budget_qualified=False,
        limits="Same selected staged actor, old/new transport at identical film coordinates/seed only; no full original constructor, complete compositions, install or45-minute qualification")
    (out/"CONTROL.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(dict(control=str(out/"CONTROL.json"), seconds=result["total_seconds"],
        state_equal=[r["state_equal"] for r in rows], comparisons=[r["comparisons"] for r in rows])), flush=True)


if __name__ == "__main__":
    main()
