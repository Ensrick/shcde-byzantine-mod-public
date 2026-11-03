"""One-pose direct native1x versus2x field/contact comparison, never promoted.

No source asset/Blender import precedes the hard-Job START gate. Original
Capture.render supplies each whole/core/horse/shield view. Its encoded packet
is discarded: this worker writes raw numeric NPZ evidence, never a changed CLY
header or production/runtime bank. Same sample counts do not prove same quality.
"""
import argparse
import copy
import json
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASE = "core_scale_steel"
ROLES = ("core", "horse", "shield")
CAMERA_FIELDS = ("W", "H", "px", "py", "ppm", "pivot_check")
RENDER_FIELDS = ("resolution_x", "resolution_y", "use_border", "use_crop_to_border",
                 "border_min_x", "border_max_x", "border_min_y", "border_max_y")


class PixelScale:
    """Retune only derived pixel coordinates; the physical camera never moves."""
    def __init__(self, capture):
        self.capture, self.cam, self.render = capture, capture.cam, capture.s.render
        self.saved = {name: copy.deepcopy(getattr(self.cam, name)) for name in CAMERA_FIELDS}
        self.render_saved = {name: getattr(self.render, name) for name in RENDER_FIELDS}
        self.config = copy.deepcopy(capture.cfg)
        self.ortho = self.cam.cam.data.ortho_scale
        self.pixel_ratio = max(self.cam.W, self.cam.H) / self.cam.ppm
        self.physical = self._physical_state()
        canvas = capture.native_cfg["canvas"]
        if self.cam.W != canvas["width"] * 2 or self.cam.H != canvas["height"] * 2:
            raise ValueError("The comparison must start from the original2x camera")

    def _physical_state(self):
        return (float(self.cam.cam.data.ortho_scale),
                tuple(tuple(float(value) for value in row) for row in self.cam.cam.matrix_world))

    def _assert_physical_unchanged(self):
        current = self._physical_state()
        if current != self.physical:
            raise RuntimeError(("Physical camera changed during pixel retune", self.physical, current))

    def set(self, scale):
        if scale not in (1, 2):
            raise ValueError("Only explicit1x/2x comparison scales are allowed")
        self._assert_physical_unchanged()
        cfg, cam = self.capture.native_cfg, self.cam
        canvas = cfg["canvas"]
        cam.W, cam.H = canvas["width"] * scale, canvas["height"] * scale
        cam.px, cam.py = [value * scale for value in canvas["pivot_px"]]
        cam.ppm = cfg["px_per_m"] * scale
        cam.pivot_check = [value * scale / 2 for value in self.saved["pivot_check"]]
        # Python framing ratios are compared with Python ratios; Blender's
        # existing float32 RNA camera values are independently kept EXACT.
        ratio = max(cam.W, cam.H) / cam.ppm
        if ratio != self.pixel_ratio:
            raise RuntimeError(("Pixel retune changed Python framing ratio", self.pixel_ratio, ratio))
        self.render.resolution_x, self.render.resolution_y = cam.W, cam.H
        self.capture.cfg["px_per_m"] = cam.ppm
        self.capture.cfg["canvas"] = dict(canvas, width=cam.W, height=cam.H,
                                          pivot_px=[cam.px, cam.py])
        self._assert_physical_unchanged()

    def restore(self):
        for name, value in self.saved.items():
            setattr(self.cam, name, value)
        for name, value in self.render_saved.items():
            setattr(self.render, name, value)
        self.capture.cfg.clear()
        self.capture.cfg.update(self.config)
        self._assert_physical_unchanged()


def field_canvas(record, width, height, np):
    rgba, depth, team, origin = [record[name] for name in ("rgba", "depth", "team", "origin")]
    x, y = origin
    h, w = rgba.shape[:2]
    if (rgba.shape != (h, w, 4) or depth.shape != (h, w) or team.shape != (h, w)
            or x < 0 or y < 0 or x+w > width or y+h > height):
        raise ValueError("Actual extracted fields exceed their declared camera canvas")
    values = np.zeros((height, width, 5), np.float32)
    z = np.full((height, width), np.inf, np.float32)
    values[y:y+h, x:x+w, :4] = rgba
    values[y:y+h, x:x+w, 4] = team
    z[y:y+h, x:x+w] = np.where(rgba[:, :, 3] > 0, depth, np.inf)
    return values, z


def compose(records, width, height, np):
    """Unquantized float-field diagnostic, not the production CLY compositor."""
    if len(records) != 3:
        raise ValueError("Exactly the three unchanged role contexts are required")
    expanded = [field_canvas(record, width, height, np) for record in records]
    values = np.stack([value for value, _ in expanded])
    depth = np.stack([z for _, z in expanded])
    order = np.argsort(-depth, axis=0, kind="stable")  # Same far-to-near tie order as the original three-way sort.
    result = np.zeros((height, width, 5), np.float64)
    for rank in range(3):
        layer = np.take_along_axis(values, order[rank:rank+1, :, :, None], axis=0)[0]
        result = layer + result * (1-layer[:, :, 3:4])
    return result, values[:, :, :, 3]


def native_grid(values, scale, np):
    if scale == 1:
        return values.astype(np.float64, copy=False)
    h, w = values.shape[:2]
    return values.reshape(h//2, 2, w//2, 2, *values.shape[2:]).mean(axis=(1, 3), dtype=np.float64)


def contact_metrics(whole, composed, alphas, np):
    difference = np.abs(whole-composed)
    contact = (alphas > 0).sum(axis=0) >= 2
    alpha_bytes = np.abs(np.rint(whole[:, :, 3]*255)-np.rint(composed[:, :, 3]*255))
    def team_mask(values):
        return np.divide(values[:, :, 4], values[:, :, 3],
                         out=np.zeros_like(values[:, :, 3]), where=values[:, :, 3] > 0)
    mask_difference = np.abs(team_mask(whole)-team_mask(composed))
    return dict(maximum_premultiplied_rgb_error=float(difference[:, :, :3].max()),
        maximum_alpha_error=float(difference[:, :, 3].max()),
        changed_alpha_bytes=int((alpha_bytes > 0).sum()), maximum_alpha_byte_difference=float(alpha_bytes.max()),
        maximum_team_coverage_error=float(difference[:, :, 4].max()),
        maximum_straight_team_mask_error=float(mask_difference.max()), contact_pixels=int(contact.sum()),
        maximum_contact_alpha_error=float(difference[:, :, 3][contact].max()) if contact.any() else 0.,
        maximum_contact_team_mask_error=float(mask_difference[contact].max()) if contact.any() else 0.,
        opaque_reference_holes=int(((whole[:, :, 3] >= 254.5/255) & (composed[:, :, 3] < .99)).sum()),
        extra_coverage_pixels=int(((whole[:, :, 3] == 0) & (composed[:, :, 3] > 0)).sum()))


class NativeScaleComparison:
    def __init__(self, capture, np, out):
        self.capture, self.np, self.out = capture, np, Path(out)

    def run(self):
        cap, np = self.capture, self.np
        camera = PixelScale(cap)
        base, aliases = cap.cases[CASE], []
        rows, summaries, native, errors = [], {}, {}, []
        try:
            for role in ROLES:
                key = "fast_native_role_" + role
                if key in cap.cases or not any(base["groups"][name] == role for name in base["objects"]):
                    raise ValueError("Three real, unmodified actor role groups are required")
                cap.cases[key] = dict(base, role=role)
                aliases.append(key)
            for scale in (2, 1):
                camera.set(scale)
                fields = {}
                for label, key in zip(("whole", *ROLES), (CASE, *aliases)):
                    if (any(light.hide_render for light in cap.source_lights)
                            or any(not light.hide_render for lights in cap.tile_lights.values() for light in lights)):
                        raise RuntimeError("Original global lights must be active; duplicate tile lights hidden")
                    began = time.monotonic()
                    packet, info, (rgba, depth, team) = cap.render(key, 0, whole=label == "whole")
                    seconds = time.monotonic()-began
                    del packet  # Original extractor's2x-declared encoded packet is never persisted or relabeled.
                    cap.assert_render_isolation()
                    record = dict(rgba=rgba, depth=depth, team=team, origin=tuple(info["origin"]))
                    fields[label] = record
                    filename = f"scale{scale}_{label}.npz"
                    np.savez_compressed(self.out/filename, **record)
                    rows.append(dict(render_scale=scale, role=label, archive=filename,
                        origin=list(record["origin"]), shape=list(rgba.shape), render_seconds=seconds,
                        packet_persisted=False, camera=cap.cam.info()))
                whole = native_grid(field_canvas(fields["whole"], cap.cam.W, cap.cam.H, np)[0], scale, np)
                composed, alphas = compose([fields[role] for role in ROLES], cap.cam.W, cap.cam.H, np)
                composed = native_grid(composed, scale, np)
                alphas = np.stack([native_grid(alpha, scale, np) for alpha in alphas])
                summaries[str(scale)] = contact_metrics(whole, composed, alphas, np)
                native[f"whole{scale}"] = whole
                native[f"composed{scale}"] = composed
                del fields, alphas
            np.savez_compressed(self.out/"native_comparisons.npz", **native)
        except Exception as error:
            errors.append(repr(error))
            (self.out/"FAILED.log").write_text(traceback.format_exc(), encoding="utf-8")
        finally:
            try:
                camera.restore()
            except Exception as error:
                errors.append("Camera restore: " + repr(error))
            for key in aliases:
                cap.cases.pop(key)
        result = dict(renders=rows, scales=summaries, errors=errors, complete=len(rows) == 8 and not errors)
        try:
            result["source_guard"] = cap.verify()
        except Exception as error:
            result["source_guard_error"] = repr(error)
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
    if (capture.s.render.engine != "CYCLES" or capture.s.cycles.samples != 64
            or capture.s.cycles.use_denoising or capture.s.cycles.use_adaptive_sampling):
        raise RuntimeError("Original Cycles64/no-denoise/no-adaptive settings changed")
    capture.snapshot(item["frames"][96])
    capture.assert_render_isolation()
    result = NativeScaleComparison(capture, np, out).run()
    result.update(schema="cat-fast-native-scale-comparison/1", action="lance_walk", phase=96,
        facing=0, source_frame=item["frames"][96], case=CASE, total_seconds=time.monotonic()-began,
        complete_bank=False, quality_equivalence_verified=False, promoted=False,
        composition="Unquantized float AOV depth, far-to-near premultiplied3-role diagnostic",
        limitations=["Onepose/facing only, no projected shadow or CLY/runtime format qualification",
                     "Role cases share exact objects/slots/groups/advance with the original full actor",
                     "2x sample averaging can change contact coverage, noise and fine material details"])
    (out/"COMPARISON.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    if not result["complete"] or "source_guard_error" in result:
        raise RuntimeError("Native-scale comparison incomplete; inspect preserved output")
    print(json.dumps(dict(comparison=str(out/"COMPARISON.json"), seconds=result["total_seconds"])), flush=True)


if __name__ == "__main__":
    main()
