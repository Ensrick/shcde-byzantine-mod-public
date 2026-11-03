"""Bounded same-actor Cycles/Eevee comparison; never a quality qualification.

No Blender, asset or array import precedes the supervisor's hard-Job handshake.
The engines keep original geometry/materials/camera/lights and64 samples, but
their lighting/GI/transparency behavior is different and remains unverified.
"""
import argparse
import json
from pathlib import Path
import struct
import sys
import time
import traceback
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASE = "core_scale_steel"
ENGINES = ("CYCLES", "BLENDER_EEVEE_NEXT")
REVIEW_ROOT = Path("C:/CodexArtReviews")
REVIEW_PREFIX = "byzantine-fast-export-"


def validate_paths(out, scratch, *, root=ROOT, review_root=REVIEW_ROOT):
    out, scratch = Path(out).resolve(), Path(scratch).resolve()
    work, reviews = (root / "_work").resolve(), review_root.resolve()
    native_scratch = (work / "cataphract-full-variants-20261028").resolve()
    review = (out.parent == reviews and out.name.startswith(REVIEW_PREFIX)
              and len(out.name) > len(REVIEW_PREFIX))
    numeric = out != work and out.is_relative_to(work)
    if (not (review or numeric) or scratch == native_scratch
            or not scratch.is_relative_to(native_scratch)
            or out == scratch or out.is_relative_to(scratch) or scratch.is_relative_to(out)):
        raise ValueError("Separate owned project/review output and native scratch paths are required")
    return out, scratch


def configure_engine(scene, engine):
    if engine not in ENGINES:
        raise ValueError("Only the two explicit comparison engines are supported")
    scene.render.engine = engine
    if scene.render.engine != engine:
        raise RuntimeError("Requested render engine did not activate")
    settings = dict(engine=engine, samples=64, new_lighting=False)
    if engine == "CYCLES":
        if (scene.cycles.samples != 64 or scene.cycles.use_denoising
                or scene.cycles.use_adaptive_sampling):
            raise RuntimeError("Original Cycles64/no-denoise/no-adaptive settings changed")
        settings["sample_property"] = "Scene.cycles.samples"
    else:
        eevee = scene.eevee
        prop = eevee.bl_rna.properties.get("taa_render_samples")
        if (prop is None or prop.type != "INT" or prop.is_readonly
                or not prop.hard_min <= 64 <= prop.hard_max):
            raise RuntimeError("Installed Eevee lacks a writable64-sample render property")
        eevee.taa_render_samples = 64
        if eevee.taa_render_samples != 64:
            raise RuntimeError("Eevee render samples did not read back64")
        settings["sample_property"] = "Scene.eevee.taa_render_samples"
        settings["inherited_eevee"] = {name: getattr(eevee, name) for name in
            ("use_raytracing", "use_fast_gi", "use_shadows", "shadow_ray_count", "shadow_step_count")
            if hasattr(eevee, name)}
    return settings


def native_png(path, rgba, origin, np):
    """Body-only display PNG: align2x samples, average linear premultiplied RGBA.

    NPZ fields stay untouched. This adds no projected ground shadow and does not
    establish native packet/compositor equivalence or artwork acceptance.
    """
    left, top = origin
    height, width = rgba.shape[:2]
    padded = np.pad(rgba, ((top % 2, (height + top) % 2),
                          (left % 2, (width + left) % 2), (0, 0)))
    h, w = padded.shape[:2]
    small = padded.reshape(h // 2, 2, w // 2, 2, 4).mean(axis=(1, 3), dtype=np.float64)
    alpha = small[:, :, 3:4]
    rgb = np.divide(small[:, :, :3], alpha, out=np.zeros_like(small[:, :, :3]), where=alpha > 0)
    rgb = np.clip(rgb, 0, 64)
    rgb = np.where(rgb <= .0031308, 12.92 * rgb, 1.055 * np.power(rgb, 1 / 2.4) - .055)
    pixels = np.rint(np.clip(np.concatenate((rgb, alpha), axis=2), 0, 1) * 255).astype(np.uint8)
    def chunk(kind, value):
        return struct.pack(">I", len(value)) + kind + value + struct.pack(">I", zlib.crc32(kind + value))
    scan = b"".join(b"\0" + row.tobytes() for row in pixels)
    header = struct.pack(">IIBBBBB", pixels.shape[1], pixels.shape[0], 8, 6, 0, 0, 0)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"sRGB", b"\0")
                          + chunk(b"IDAT", zlib.compress(scan)) + chunk(b"IEND", b""))
    return dict(origin_native=[left // 2, top // 2], size=[pixels.shape[1], pixels.shape[0]],
                scope="Body-only display conversion; no projected shadow or quality verdict")


class EngineComparison:
    def __init__(self, capture, bpy, np, out):
        self.capture, self.bpy, self.np, self.out = capture, bpy, np, Path(out)

    def run(self):
        capture, scene = self.capture, self.capture.s
        original_engine = scene.render.engine
        missing = object()
        try:
            original_samples = scene.eevee.taa_render_samples
        except Exception:
            original_samples = missing  # configure_engine records unsupported Eevee explicitly.
        rows, restoration_errors = [], []
        try:
            for engine in ENGINES:
                row = dict(engine=engine, rendered=False)
                began = time.monotonic()
                try:
                    row["settings"] = configure_engine(scene, engine)
                    update = getattr(self.bpy.context.view_layer, "update_render_passes", None)
                    if update:
                        update()
                    if any(light.hide_render for light in capture.source_lights):
                        raise RuntimeError("Original global key/fill lights must remain active")
                    if any(not light.hide_render for lights in capture.tile_lights.values() for light in lights):
                        raise RuntimeError("Duplicate tiled lights must stay hidden")
                    setup = time.monotonic()
                    packet, info, (rgba, depth, team) = capture.render(CASE, 0, whole=True)
                    rendered = time.monotonic()
                    capture.assert_render_isolation()
                    self.np.savez_compressed(self.out / (engine + ".npz"), rgba=rgba, depth=depth,
                                            team=team, origin=self.np.array(info["origin"], self.np.int32))
                    display = native_png(self.out / (engine + ".png"), rgba, info["origin"], self.np)
                    row.update(rendered=True, native_info=info, display=display,
                        engine_setup_seconds=setup-began, render_and_native_fields_seconds=rendered-setup,
                        archive_seconds=time.monotonic()-rendered)
                    del packet, rgba, depth, team
                except Exception as error:
                    row.update(error=repr(error), stage="Original engine/render/field extraction or evidence failed")
                    (self.out / (engine + "_FAILED.log")).write_text(traceback.format_exc(), encoding="utf-8")
                rows.append(row)
                if not row["rendered"]:
                    break
        finally:
            try:
                if scene.render.engine != original_engine:
                    scene.render.engine = original_engine
            except Exception as error:
                restoration_errors.append("engine: " + repr(error))
            try:
                if original_samples is not missing and scene.eevee.taa_render_samples != original_samples:
                    scene.eevee.taa_render_samples = original_samples
            except Exception as error:
                restoration_errors.append("samples: " + repr(error))
        result = dict(engines=rows, restoration_errors=restoration_errors,
                      both_engines_rendered=len(rows) == 2 and all(r["rendered"] for r in rows))
        try:
            result["source_guard"] = capture.verify()
        except Exception as error:
            result["source_guard_error"] = repr(error)
        return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--action", choices=["lance_walk"], default="lance_walk")
    parser.add_argument("--phase", type=int, choices=[96], default=96)
    parser.add_argument("--face", type=int, choices=[0], default=0)
    parser.add_argument("--case", choices=[CASE], default=CASE)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    import bpy
    import numpy as np
    from selective import SelectiveCapture
    out, scratch = validate_paths(args.out, args.scratch)
    if scratch.exists() and any(scratch.iterdir()):
        raise ValueError("Retain previous scratch; choose a fresh owned directory")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Retain previous comparison evidence; choose an empty output")
    item = next(x for x in json.loads((ROOT / "art/cataphract/production/full_variants_20261028/inputs.json")
                .read_text(encoding="utf-8"))["actions"] if x["action"] == args.action)
    began = time.monotonic()
    capture = SelectiveCapture(item, scratch, selected=[CASE])
    canvas = capture.native_cfg["canvas"]
    if (capture.cam.W != canvas["width"] * 2 or capture.cam.H != canvas["height"] * 2
            or capture.s.render.threads != 2):
        raise RuntimeError("Original2x camera canvas/two-thread settings changed")
    constructed = time.monotonic()
    capture.snapshot(item["frames"][args.phase])
    capture.assert_render_isolation()
    snapshotted = time.monotonic()
    result = EngineComparison(capture, bpy, np, out).run()
    result.update(schema="cat-fast-eevee-comparison/1", action=args.action, phase=args.phase,
        facing=args.face, case=CASE, source_frame=item["frames"][args.phase],
        construction_seconds=constructed-began, snapshot_seconds=snapshotted-constructed,
        total_seconds=time.monotonic()-began, sampling=dict(samples_per_engine=64, supersampling=2),
        render_canvas=[capture.cam.W, capture.cam.H], native_canvas=canvas,
        complete_bank=False, quality_equivalence_verified=False, promoted=False,
        limitations=["Different render engines; same sample count is not equivalent integration",
                     "Eevee GI, world/environment and transparency differences remain unverified",
                     "One full actor/facing/phase only; no all-action/variant/native-game qualification"])
    (out / "COMPARISON.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    if not result["both_engines_rendered"] or result["restoration_errors"] or "source_guard_error" in result:
        raise RuntimeError("Comparison incomplete; inspect preserved COMPARISON.json and engine failure log")
    print(json.dumps(dict(comparison=str(out / "COMPARISON.json"), total_seconds=result["total_seconds"])), flush=True)


if __name__ == "__main__":
    main()
