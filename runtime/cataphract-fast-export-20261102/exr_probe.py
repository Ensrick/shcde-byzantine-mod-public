"""Four fixed-film native renders testing only lossless EXR compression.

No bank, installation, quality/speed qualification or new rendering math. Run
only through the bounded supervisor with --job-gib5.5 and --timeout600.
"""
import argparse
from contextlib import contextmanager
import hashlib
import inspect
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / "art/cataphract/production/full_variants_20261028"
HELPERS = tuple("runtime/cataphract-fast-export-20261102/"+name for name in
    ("exr_probe.py", "selective.py", "snapshot.py", "source_refs.py", "prepared_refs.py", "material_probe.py")) + tuple(
    "art/cataphract/production/full_variants_20261028/"+name for name in
    ("capture.py", "tiled_capture.py", "layer_packet.py"))
CODECS = ("ZIP", "ZIP", "NONE", "NONE")


def committed_helpers(source_ref):
    rows = {}
    for relative in HELPERS:
        raw = (ROOT/relative).read_bytes()
        canonical = subprocess.check_output(["git", "-C", str(ROOT), "show", source_ref+":"+relative],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=10)
        if raw.replace(b"\r\n", b"\n") != canonical:
            raise RuntimeError("Uncommitted EXR probe helper: "+relative)
        rows[relative] = hashlib.sha256(raw).hexdigest()
    return rows


def validate_budget(token):
    budget = token.get("jobCommitLimitBytes")
    if type(budget) is not int or not 0 < budget <= 11*2**29:
        raise RuntimeError("EXR pilot requires a hard Job cap of at most5.5GiB")


@contextmanager
def codec_scope(capture, codec):
    if codec not in ("ZIP", "NONE"):
        raise ValueError("Only the two lossless EXR codecs are permitted")
    formats = (capture.out.format, capture.fields.format)
    for fmt, mode in zip(formats, ("RGBA", "BW")):
        if (fmt.file_format, fmt.color_depth, fmt.color_mode) != ("OPEN_EXR", "32", mode):
            raise RuntimeError("Original32-bit native EXR node contract changed")
    previous = [fmt.exr_codec for fmt in formats]
    try:
        for fmt in formats:
            fmt.exr_codec = codec
        yield
    finally:
        for fmt, value in zip(formats, previous):
            fmt.exr_codec = value


class Delegate:
    def __init__(self, original, **overrides):
        self.original, self.overrides = original, overrides
    def __getattr__(self, name):
        return self.overrides[name] if name in self.overrides else getattr(self.original, name)


class NativeReadObserver:
    """Module-local delegate: actual load/remove/pixel methods remain native."""
    def __init__(self, module, real_bpy, scratch):
        self.module, self.real, self.scratch = module, real_bpy, scratch.resolve()
        self.rows = []
    def load(self, filepath, *args, **kwargs):
        path = Path(filepath).resolve()
        if path.parent != self.scratch or not re.fullmatch(r"current_(rgba|z|zaid|team|weight)_[0-9]+\.exr", path.name):
            raise RuntimeError("Native image reader escaped owned current EXRs")
        size, began = path.stat().st_size, time.perf_counter()
        image = self.real.data.images.load(filepath, *args, **kwargs)
        self.rows.append(dict(file=path.name, bytes=size, load_seconds=time.perf_counter()-began))
        return image
    def __enter__(self):
        if self.module.bpy is not self.real:
            raise RuntimeError("Original native bpy module is already wrapped")
        images = Delegate(self.real.data.images, load=self.load)
        self.proxy = Delegate(self.real, data=Delegate(self.real.data, images=images))
        self.module.bpy = self.proxy
        return self
    def __exit__(self, *_):
        if self.module.bpy is not self.proxy:
            raise RuntimeError("Native observer ownership changed during the synchronous render")
        self.module.bpy = self.real


def fixed_state(capture):
    scene, camera = capture.s, capture.cam.cam
    r, cycles = scene.render, scene.cycles
    return dict(engine=r.engine, device=cycles.device, samples=int(cycles.samples), seed=int(cycles.seed),
        animated_seed=bool(cycles.use_animated_seed), adaptive=bool(cycles.use_adaptive_sampling),
        denoise=bool(cycles.use_denoising), filter_width=float(cycles.filter_width), threads=int(r.threads),
        resolution=[int(r.resolution_x), int(r.resolution_y), int(r.resolution_percentage)],
        border=[bool(r.use_border), bool(r.use_crop_to_border), float(r.border_min_x), float(r.border_max_x),
                float(r.border_min_y), float(r.border_max_y)],
        camera_matrix=[[float(x) for x in row] for row in camera.matrix_world],
        ortho_scale=float(camera.data.ortho_scale), clip=[float(camera.data.clip_start), float(camera.data.clip_end)])


def validate_native(capture):
    state = fixed_state(capture)
    if (state["engine"] != "CYCLES" or state["device"] != "GPU" or state["samples"] != 64
            or state["seed"] != 0 or state["animated_seed"] or state["adaptive"] or state["denoise"]
            or state["filter_width"] != .75 or state["threads"] != 2
            or capture.cam.W != 768 or capture.cam.H != 768 or capture.mask_mode != "native"):
        raise RuntimeError("Original fixed64-sample2x GPU settings are required")


def raw_comparison(left, right):
    import numpy as np
    result = {}
    for name, a, b in zip(("rgba", "depth", "team"), left, right):
        if a.dtype != np.float32 or b.dtype != np.float32 or a.shape != b.shape:
            raise ValueError("Native float32 fields/shapes differ")
        finite = np.isfinite(a) & np.isfinite(b)
        delta = np.abs(a[finite].astype(np.float64)-b[finite].astype(np.float64))
        bits = np.count_nonzero(np.ascontiguousarray(a).view(np.uint32) != np.ascontiguousarray(b).view(np.uint32))
        result[name] = dict(bitwise_changed_values=int(bits), total_values=int(a.size),
            finite_numeric_changed_values=int(np.count_nonzero(delta)),
            maximum_finite_difference=float(delta.max()) if delta.size else 0.,
            nonfinite_pattern_changes=int(np.count_nonzero(np.isfinite(a) != np.isfinite(b))))
    result["all_float_bits_exact"] = all(result[n]["bitwise_changed_values"] == 0 for n in ("rgba", "depth", "team"))
    return result


def packet_fields(packet):
    import numpy as np
    magic, w, h, x, y, scale, flags = struct.unpack("<4s6H", packet[:16])
    if magic != b"CLY1" or scale != 2 or flags or not 1 <= w*h <= 768*768 or x+w > 768 or y+h > 768:
        raise ValueError("Original finite CLY1 header required")
    decoder = zlib.decompressobj(-15)
    raw = decoder.decompress(packet[16:], w*h*12+1)
    if len(raw) != w*h*12 or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("Invalid bounded native CLY1 payload")
    return (x, y, w, h), np.frombuffer(raw, "<u2").reshape(h, w, 6)


def compare_trials(left, right):
    import numpy as np
    result = dict(raw=raw_comparison(left["arrays"], right["arrays"]),
                  encoded_packet_exact=left["packet"] == right["packet"])
    a, af = packet_fields(left["packet"])
    b, bf = packet_fields(right["packet"])
    result["native_packet_extent_exact"] = a == b
    if a == b:
        result["native_half_bits_changed"] = {name: int(np.count_nonzero(af[:, :, i] != bf[:, :, i]))
            for i, name in enumerate(("red", "green", "blue", "alpha", "team", "depth_mm"))}
    return result


def render_trials(capture, native_class, native_module, real_bpy, out):
    import numpy as np
    runs, states, rows = [], [], []
    began = time.monotonic()
    for index, codec in enumerate(CODECS):
        if time.monotonic()-began > 540:
            raise RuntimeError("Finite EXR trial time allowance expired")
        capture.restore_single()
        validate_native(capture)
        with codec_scope(capture, codec), NativeReadObserver(native_module, real_bpy, capture.scratch) as observer:
            start = time.perf_counter()
            packet, info, arrays = native_class.render(capture, "horse_Bay", 0)
            elapsed = time.perf_counter()-start
            state = fixed_state(capture)
        if states and state != states[0]:
            raise RuntimeError("Fixed native film/camera/sampling changed across codec trials")
        states.append(state)
        rgba, depth, team = arrays
        if (rgba.dtype != np.float32 or depth.dtype != np.float32 or team.dtype != np.float32
                or rgba.ndim != 3 or rgba.shape[2] != 4 or depth.shape != rgba.shape[:2]
                or team.shape != depth.shape or depth.size > 768*768):
            raise RuntimeError("Native returned fields exceed the finite float32 contract")
        if {r["file"].split("_")[1] for r in observer.rows} != {"rgba", "z", "zaid", "team", "weight"} or len(observer.rows) != 5:
            raise RuntimeError("The actual native array reader did not consume exactly five EXRs")
        stem = f"{index}_{codec}"
        with (out/(stem+".npz")).open("xb") as stream:
            np.savez(stream, rgba=rgba, depth=depth, team=team)
        with (out/(stem+".cly")).open("xb") as stream:
            stream.write(packet)
        rows.append(dict(index=index, codec=codec, cold=index == 0, native_render_seconds=elapsed,
            packet_sha256=hashlib.sha256(packet).hexdigest(), packet_bytes=len(packet),
            npz_sha256=hashlib.sha256((out/(stem+".npz")).read_bytes()).hexdigest(), info=info,
            raw_field_bytes=sum(a.nbytes for a in arrays), exr_files=observer.rows,
            exr_bytes=sum(r["bytes"] for r in observer.rows), fixed_state=state))
        runs.append(dict(packet=packet, arrays=arrays))
    comparisons = {f"{a}_{CODECS[a]}_vs_{b}_{CODECS[b]}": compare_trials(runs[a], runs[b])
                   for a in range(4) for b in range(a+1, 4)}
    return rows, comparisons


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--cache", type=Path, default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    validate_budget(json.loads(args.start_token.read_text(encoding="utf-8")))
    # Native/array imports must remain below both actual Job and source gates.
    if not re.fullmatch("[0-9a-f]{40}", args.source_ref):
        raise ValueError("An explicit committed source is required")
    sources = committed_helpers(args.source_ref)
    import bpy
    from selective import SelectiveCapture
    from source_refs import load_prepared
    out, scratch = args.out.resolve(), args.scratch.resolve()
    work = (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    if not out.is_relative_to(work) or out == work or not args.cache.resolve().is_relative_to(work):
        raise ValueError("Finite evidence/cache must stay in owned fast-export work")
    scratch_root = (ROOT/"_work/cataphract-full-variants-20261028").resolve()
    if not scratch.is_relative_to(scratch_root) or scratch == scratch_root:
        raise ValueError("Native scratch must stay below the frozen permitted work root")
    if scratch.exists() and (not scratch.is_dir() or any(scratch.iterdir())):
        raise ValueError("Retain prior native scratch; choose an empty owned directory")
    if (scratch.parent == scratch_root or (scratch.parent.exists()
            and any(path != scratch for path in scratch.parent.iterdir()))):
        raise ValueError("Native failure diagnostics require a new pilot-owned scratch parent")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Retain previous EXR evidence; use an empty output directory")
    loadout = sys.modules["loadout"]
    if Path(loadout.__file__).resolve() != (FROZEN/"loadout.py").resolve():
        raise RuntimeError("Actual frozen native loadout module required")
    def refuse_discovery():
        raise RuntimeError("EXR pilot requires an already verified prepared-cache hit")
    began = time.monotonic()
    prepared, receipt = load_prepared(args.cache, ROOT, loadout, discovery_context_factory=refuse_discovery)
    if receipt.get("hit") is not True:
        raise RuntimeError("Actual verified prepared cache hit required")
    item = next(a for a in json.loads((FROZEN/"inputs.json").read_text())["actions"] if a["action"] == "lance_walk")
    capture = SelectiveCapture(item, scratch, selected=["horse_Bay"], prepared=prepared)
    native_classes = [c for c in type(capture).__mro__ if c.__name__ == "Capture" and Path(inspect.getfile(c)).resolve() == FROZEN/"capture.py"]
    if len(native_classes) != 1:
        raise RuntimeError("Actual original native Capture class is required")
    native_class = native_classes[0]
    native_module = sys.modules[native_class.__module__]
    guard_before = capture.verify()
    capture.snapshot(item["frames"][96])
    rows, comparisons = render_trials(capture, native_class, native_module, bpy, out)
    guard = capture.verify()
    sources_after = committed_helpers(args.source_ref)
    if sources != sources_after:
        raise RuntimeError("Pilot helpers changed during rendering")
    result = dict(schema="cat-fast-native-exr-codec-probe/1", source_ref=args.source_ref, source_files=sources,
        action="lance_walk", phase=96, source_frame=item["frames"][96], face=0, case="horse_Bay",
        prepared_cache=receipt, source_guard_before=guard_before, source_guard=guard,
        trials=rows, comparisons=comparisons, total_seconds=time.monotonic()-began,
        warm_zip_seconds=rows[1]["native_render_seconds"], warm_none_seconds=[r["native_render_seconds"] for r in rows[2:]],
        original_render_source=str(FROZEN/"capture.py"), full_budget_qualified=False, native_quality_qualified=False,
        complete_bank=False, installed=False,
        limits="Finite fixed-film one-part codec-only experiment. ColdZIP separate; ZIPrepeat, NONErepeat and cross-codec field/packet bits reported independently. No repeat noise tolerance inferred. NPZ writing/hashing excluded from native_render_seconds; observer stat/load timing included. Main helper bpy binding and both node codecs restore synchronously; no original model/material/pass change.")
    with (out/"EXR_PROBE.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print(json.dumps(dict(report=str(out/"EXR_PROBE.json"), warm_zip=result["warm_zip_seconds"], warm_none=result["warm_none_seconds"])), flush=True)


if __name__ == "__main__":
    main()
