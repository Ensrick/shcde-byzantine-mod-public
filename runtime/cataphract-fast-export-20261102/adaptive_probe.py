"""Finite native1x Cycles sampling experiment; no production/quality promotion.

The supervisor pins sources and establishes its hard Job before the START
gate releases any Blender/array/source import. The1024-sample image is a finite
Monte Carlo reference, not ground truth. Geometry, motion and shaders stay native.
"""
import argparse
import json
from pathlib import Path
import struct
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASE = "core_scale_steel"
MODES = (("fixed64", dict(samples=64, use_adaptive_sampling=False)),
         ("adaptive64", dict(samples=64, use_adaptive_sampling=True,
                             adaptive_min_samples=8, adaptive_threshold=.001)),
         ("adaptive128", dict(samples=128, use_adaptive_sampling=True,
                              adaptive_min_samples=16, adaptive_threshold=.001)),
         ("reference1024", dict(samples=1024, use_adaptive_sampling=False)))
SAMPLING = ("samples", "use_adaptive_sampling", "adaptive_min_samples", "adaptive_threshold")
CYCLES_FIXED = ("seed", "use_animated_seed", "use_denoising", "time_limit",
                "pixel_filter_type", "filter_width")
RENDER_FIXED = ("engine", "film_transparent", "resolution_percentage")


class SamplingScope:
    """Only explicitly supported Cycles sampling RNA is writable in this arm."""
    def __init__(self, scene):
        self.scene, self.cycles = scene, scene.cycles
        self.saved = self.read()
        self.fixed = self.invariants()
        if (self.fixed["render"]["engine"] != "CYCLES" or self.saved["samples"] != 64
                or self.saved["use_adaptive_sampling"] or self.fixed["cycles"]["use_denoising"]
                or self.fixed["cycles"]["time_limit"] != 0):
            raise RuntimeError("Original fixed64/no-denoise/unlimited Cycles settings required")
        for name, value in self.saved.items():
            self.require_property(name, value)

    def read(self):
        return {name: getattr(self.cycles, name) for name in SAMPLING}

    def invariants(self):
        return dict(cycles={name: getattr(self.cycles, name) for name in CYCLES_FIXED},
                    render={name: getattr(self.scene.render, name) for name in RENDER_FIXED})

    def assert_unchanged(self):
        if self.invariants() != self.fixed:
            raise RuntimeError("Film/seed/denoise/filter or engine changed during sampling probe")

    def require_property(self, name, value):
        prop = self.cycles.bl_rna.properties.get(name)
        kind = "BOOLEAN" if type(value) is bool else "INT" if type(value) is int else "FLOAT"
        if (prop is None or prop.type != kind or prop.is_readonly
                or (kind != "BOOLEAN" and not prop.hard_min <= value <= prop.hard_max)):
            raise RuntimeError("Installed Cycles sampling RNA incompatible: " + name)

    def configure(self, overrides):
        self.assert_unchanged()
        requested = dict(self.saved, **overrides)
        for name, value in requested.items():
            self.require_property(name, value)
        for name, value in requested.items():
            setattr(self.cycles, name, value)
        actual = self.read()
        for name, value in requested.items():
            expected = (value, struct.unpack("<f", struct.pack("<f", value))[0]) if type(value) is float else (value,)
            if actual[name] not in expected:
                raise RuntimeError(("Sampling RNA readback differs", name, value, actual[name]))
        self.assert_unchanged()
        return actual

    def restore(self):
        errors = []
        for name, value in self.saved.items():
            try:
                setattr(self.cycles, name, value)
            except Exception as error:
                errors.append(name + ": " + repr(error))
        if errors or self.read() != self.saved:
            raise RuntimeError(("Sampling restoration failed", errors, self.read(), self.saved))
        self.assert_unchanged()


def error_stats(error, mask, np):
    """Signed scalar/channel errors; no quantization, clipping or empty-region zeros."""
    values = error[mask].astype(np.float64, copy=False).reshape(-1)
    if not values.size:
        return dict(pixels=int(mask.sum()), values=0, mse=None, rmse=None,
                    signed_bias=None, absolute_p95=None, absolute_p99=None, maximum_absolute=None)
    absolute = np.abs(values)
    mse = float(np.mean(values*values))
    return dict(pixels=int(mask.sum()), values=int(values.size), mse=mse, rmse=mse**.5,
                signed_bias=float(values.mean()), absolute_p95=float(np.percentile(absolute, 95)),
                absolute_p99=float(np.percentile(absolute, 99)), maximum_absolute=float(absolute.max()))


def quality_metrics(candidate, reference, candidate_z, reference_z, np):
    if (candidate.shape != reference.shape or candidate.ndim != 3 or candidate.shape[2] != 5
            or candidate_z.shape != reference.shape[:2] or reference_z.shape != candidate_z.shape
            or not np.isfinite(candidate).all() or not np.isfinite(reference).all()):
        raise ValueError("Finite, aligned native full-canvas RGBA/team fields required")
    ca, ra = candidate[:, :, 3], reference[:, :, 3]
    covered = (ca > 0) | (ra > 0)
    opaque = (ca >= 254.5/255) & (ra >= 254.5/255)
    edges = covered & ~opaque
    def straight(values):
        return np.divide(values[:, :, :3], values[:, :, 3:4],
                         out=np.zeros_like(values[:, :, :3]), where=values[:, :, 3:4] > 0)
    crgb, rrgb = straight(candidate), straight(reference)
    luma = rrgb @ np.array([.2126, .7152, .0722])
    reference_opaque = ra >= 254.5/255
    threshold = float(np.percentile(luma[reference_opaque], 95)) if reference_opaque.any() else None
    highlights = reference_opaque & (luma >= threshold) if threshold is not None else np.zeros_like(covered)
    regions = dict(covered=covered, opaque=opaque, edges=edges, reference_highlights=highlights)
    premul = candidate[:, :, :3].astype(np.float64)-reference[:, :, :3]
    rgb = {name: dict(premultiplied=error_stats(premul, mask, np),
                     unpremultiplied=error_stats(crgb.astype(np.float64)-rrgb, mask, np))
           for name, mask in regions.items()}
    def team(values):
        return np.divide(values[:, :, 4], values[:, :, 3],
                         out=np.zeros_like(values[:, :, 4]), where=values[:, :, 3] > 0)
    valid_depth = (ca > 0) & (ra > 0) & np.isfinite(candidate_z) & np.isfinite(reference_z)
    depth_error = np.zeros_like(candidate_z, dtype=np.float64)
    np.subtract(candidate_z, reference_z, out=depth_error, where=valid_depth)
    alpha_error = ca.astype(np.float64)-ra
    spatial = {}
    for axis, name in ((0, "vertical"), (1, "horizontal")):
        pair = opaque[1:, :] & opaque[:-1, :] if axis == 0 else opaque[:, 1:] & opaque[:, :-1]
        spatial[name] = error_stats(np.diff(premul, axis=axis), pair, np)
    return dict(rgb=rgb, alpha=error_stats(alpha_error, covered, np),
        changed_alpha_bytes=int((np.rint(ca*255) != np.rint(ra*255)).sum()),
        team_premultiplied=error_stats(candidate[:, :, 4].astype(np.float64)-reference[:, :, 4], covered, np),
        team_unpremultiplied=error_stats(team(candidate).astype(np.float64)-team(reference), covered, np),
        depth_metres=error_stats(depth_error, valid_depth, np),
        spatial_residual_neighbor_difference=spatial, highlight_luma_p95=threshold,
        spatial_scope="Residual roughness against a finite reference; not an independent noise estimator")


class AdaptiveComparison:
    def __init__(self, capture, np, out, pixel_scale, field_canvas):
        self.capture, self.np, self.out = capture, np, Path(out)
        self.pixel_scale, self.field_canvas = pixel_scale, field_canvas

    def run(self):
        cap, np = self.capture, self.np
        scope = camera = None
        rows, fields, errors, comparisons = [], {}, [], {}
        original = {}
        try:
            scope, camera = SamplingScope(cap.s), self.pixel_scale(cap)
            original = dict(sampling=scope.saved, invariants=scope.fixed)
            camera.set(1)
            for name, requested in MODES:
                actual = scope.configure(requested)
                if (any(light.hide_render for light in cap.source_lights)
                        or any(not light.hide_render for group in cap.tile_lights.values() for light in group)):
                    raise RuntimeError("Original global lights must be active; duplicate tile lights hidden")
                began = time.monotonic()
                packet, info, (rgba, depth, team) = cap.render(CASE, 0, whole=True)
                seconds = time.monotonic()-began
                del packet  # Never persist the original extractor's2x-declared packet.
                scope.assert_unchanged()
                camera._assert_physical_unchanged()
                cap.assert_render_isolation()
                record = dict(rgba=rgba, depth=depth, team=team, origin=tuple(info["origin"]))
                fields[name] = self.field_canvas(record, cap.cam.W, cap.cam.H, np)
                archive = name + ".npz"
                np.savez_compressed(self.out/archive, **record)
                rows.append(dict(mode=name, requested=requested, actual_sampling=actual,
                    render_and_native_fields_seconds=seconds, archive=archive, native_info=info,
                    camera=cap.cam.info(), packet_persisted=False))
            reference, reference_z = fields["reference1024"]
            for name, _ in MODES[:-1]:
                comparisons[name] = quality_metrics(fields[name][0], reference, fields[name][1], reference_z, np)
        except Exception as error:
            errors.append(repr(error))
            (self.out/"FAILED.log").write_text(traceback.format_exc(), encoding="utf-8")
        finally:
            for name, value in (("sampling", scope), ("camera", camera)):
                if value is not None:
                    try:
                        value.restore()
                    except Exception as error:
                        errors.append(name + " restore: " + repr(error))
        result = dict(renders=rows, original=original, comparisons=comparisons, errors=errors,
                      complete=len(rows) == 4 and len(comparisons) == 3 and not errors)
        try:
            result["source_guard"] = cap.verify()
        except Exception as error:
            result["source_guard_error"] = repr(error)
            result["complete"] = False
        return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--"+name, required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    import numpy as np
    from selective import SelectiveCapture
    from native_scale_probe import PixelScale, field_canvas
    out, scratch = args.out.resolve(), args.scratch.resolve()
    work = (ROOT/"_work").resolve()
    scratch_root = (work/"cataphract-full-variants-20261028").resolve()
    if (out == work or not out.is_relative_to(work) or scratch == scratch_root
            or not scratch.is_relative_to(scratch_root) or out == scratch
            or out.is_relative_to(scratch) or scratch.is_relative_to(out)):
        raise ValueError("Separate owned numeric output and native scratch are required")
    if scratch.exists() and any(scratch.iterdir()):
        raise ValueError("Retain previous scratch and choose a fresh directory")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Retain previous comparison output")
    item = next(x for x in json.loads((ROOT/"art/cataphract/production/full_variants_20261028/inputs.json")
                .read_text(encoding="utf-8"))["actions"] if x["action"] == "lance_walk")
    began = time.monotonic()
    capture = SelectiveCapture(item, scratch, selected=[CASE])
    capture.snapshot(item["frames"][96])
    capture.assert_render_isolation()
    result = AdaptiveComparison(capture, np, out, PixelScale, field_canvas).run()
    try:
        view_cycles = capture.s.view_layers[0].cycles
        prop = view_cycles.bl_rna.properties.get("pass_debug_sample_count")
        debug = dict(available=prop is not None,
                     enabled=getattr(view_cycles, "pass_debug_sample_count", None), measured=False,
                     reason="No extra pass/compositor route added to native capture")
    except Exception as error:
        debug = dict(available=False, measured=False, reason=repr(error))
    result.update(schema="cat-fast-adaptive-native1x/1", action="lance_walk", phase=96, facing=0,
        source_frame=item["frames"][96], case=CASE, total_seconds=time.monotonic()-began,
        complete_bank=False, quality_equivalence_verified=False, promoted=False,
        debug_sample_count=debug,
        limitations=["One pose/facing/context only; no motion/all-variant visual qualification",
            "1024 fixed samples is a finite Monte Carlo reference, not ground truth",
            "Same seed/film does not establish identical sample sequences or quality",
            "Body-only native1x fields; no shadow/CLY/compositor/runtime change"])
    (out/"COMPARISON.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    if not result["complete"]:
        raise RuntimeError("Adaptive comparison incomplete; inspect preserved output")
    print(json.dumps(dict(comparison=str(out/"COMPARISON.json"), seconds=result["total_seconds"])), flush=True)


if __name__ == "__main__":
    main()
