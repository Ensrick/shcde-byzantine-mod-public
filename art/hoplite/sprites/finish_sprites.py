"""Finish raw Hoplite renders into game sprites: ground shadow, _m mask, edge refusal (system Python + Pillow).

Method from the paused Expansion mod (the author's own project), code reused, no donor or Firefly data:
ranger-sprite-prototype/finish_ranger_refinement.py and ranger_body_finish.py.

Per frame (out/raw/<group>/frames.json -> out/frames/<group>/):
  - shadow: the union of the projected posed-mesh triangles (spear excluded) rasterised at 3x, Lanczos down,
    multiplied once by 149/255, pure black, composited UNDER the straight-alpha beauty;
  - <key>_m.png: R = team region from the raw mask, weighted by body alpha / final alpha so shadow-only and
    edge pixels get no team colour; G = the native screen-row cutaway ramp; B = 0; A = the final alpha;
  - no outline;
  - refusal: any pixel of body or shadow on the canvas border stops the run (exit 2): enlarge the canvas,
    never shrink the model.
Also measures, from the raw mask's shield (G) and spear (B) channels, where the shield and spear sit on
screen, for the facing check in pack_sprites.py.

  py -3 art/hoplite/sprites/finish_sprites.py --groups idle walk walk_x melee_level
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent


def parse():
    p = argparse.ArgumentParser()
    p.add_argument("--raw", type=Path, default=HERE / "out" / "raw")
    p.add_argument("--out", type=Path, default=HERE / "out" / "frames")
    p.add_argument("--groups", nargs="+", required=True)
    p.add_argument("--body-finish", action="store_true",
                   help="the Ranger's interior sharpening and saturation 1.1 (off by default; not in the brief)")
    return p.parse_args()


# ranger_body_finish.py (Expansion), unchanged except for names
def _blur_scalar(values, radius):
    image = Image.fromarray(np.rint(np.clip(values, 0, 1) * 255).astype(np.uint8))
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float64) / 255


def finish_body(image, *, midtone_gamma=1, saturation=1.1, sharp_amount=.8):
    pixels = np.asarray(image.convert("RGBA")).copy()
    rgb = pixels[:, :, :3].astype(np.float64) / 255
    alpha = pixels[:, :, 3].astype(np.float64) / 255
    luma = rgb @ np.array([.2126, .7152, .0722])
    lifted = np.power(luma, midtone_gamma)
    toe = np.clip(luma / .08, 0, 1)
    toe = toe * toe * (3 - 2 * toe)
    lifted = luma + (lifted - luma) * toe
    chroma = (rgb - luma[:, :, None]) * (lifted / np.maximum(luma, 1e-6))[:, :, None]
    chroma *= saturation
    blurred_alpha = _blur_scalar(alpha, .7)
    blurred_luma = _blur_scalar(lifted * alpha, .7) / np.maximum(blurred_alpha, 1e-6)
    residual = lifted - blurred_luma
    residual = np.sign(residual) * np.maximum(np.abs(residual) - 2 / 255, 0)
    interior = np.asarray(image.getchannel("A").filter(ImageFilter.MinFilter(3))) >= 250
    detail = np.clip(residual * sharp_amount, -8 / 255, 8 / 255) * interior
    target = np.clip(lifted + detail, 0, 1)
    capacity = np.where(chroma > 0, (1 - target[:, :, None]) / np.maximum(chroma, 1e-9),
                        target[:, :, None] / np.maximum(-chroma, 1e-9))
    fit = np.minimum(1, np.min(capacity, axis=2))
    result = target[:, :, None] + chroma * fit[:, :, None]
    pixels[:, :, :3] = np.rint(np.clip(result, 0, 1) * 255).astype(np.uint8)
    pixels[alpha == 0, :3] = 0
    return Image.fromarray(pixels)


def shadow_coverage(pts, tris, size, ss):
    """Union of projected triangles as one opaque coverage, rasterised at ss x and Lanczos-reduced."""
    w, h = size
    big = Image.new("L", (w * ss, h * ss), 0)
    draw = ImageDraw.Draw(big)
    p = pts * ss - 0.5                      # pixel-edge coordinates -> Pillow's pixel-centre coordinates
    for a, b, c in tris:
        draw.polygon([tuple(p[a]), tuple(p[b]), tuple(p[c])], fill=255)
    return big.resize((w, h), Image.Resampling.LANCZOS)


def centroid(weight):
    tot = float(weight.sum())
    if tot <= 0:
        return None, 0.0
    ys, xs = np.indices(weight.shape)
    return [round(float((xs * weight).sum() / tot) + 0.5, 2), round(float((ys * weight).sum() / tot) + 0.5, 2)], tot


def finish_group(args, group):
    raw_dir, out_dir = args.raw / group, args.out / group
    man = json.loads((raw_dir / "frames.json").read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    cam, sh, mk = man["camera"], man["shadow"], man["mask"]
    W, H = cam["canvas"]
    px, py_top = cam["pivot_px_top_left"]
    rows = np.arange(H, dtype=np.float64)[:, None]
    green = np.clip(np.rint(mk["green_intercept"] + mk["green_slope_per_px"] * (rows - py_top)), 0, 255)
    green = np.broadcast_to(green, (H, W)).astype(np.uint8)
    topo_cache = {}
    finished, clipped = [], []
    for f in man["frames"]:
        beauty = Image.open(raw_dir / f["image"]).convert("RGBA")
        raw_m = Image.open(raw_dir / f["raw_mask"]).convert("RGBA")
        assert beauty.size == raw_m.size == (W, H), (f["key"], beauty.size, raw_m.size)
        body_a = np.asarray(beauty.getchannel("A"))
        raw = np.asarray(raw_m).astype(np.float64)
        npz = np.load(raw_dir / f["shadow"])
        topo_name = str(npz["topology"])
        if topo_name not in topo_cache:
            topo_cache[topo_name] = np.load(raw_dir / topo_name)
        pts = npz["pts32"].astype(np.float64) / 32.0
        cover = shadow_coverage(pts, topo_cache[topo_name], (W, H), sh["supersample"])
        shadow = cover.point(lambda v: round(v * sh["alpha"] / 255))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.putalpha(shadow)
        src = finish_body(beauty) if args.body_finish else beauty
        assert np.array_equal(np.asarray(src.getchannel("A")), body_a)
        combined = Image.alpha_composite(layer, src)
        out_a = np.asarray(combined.getchannel("A"))
        # mask: R team (straight raw R x body share of the final alpha), G ramp, B 0, A final
        m = np.zeros((H, W, 4), dtype=np.uint8)
        share = body_a.astype(np.float64) / np.maximum(out_a.astype(np.float64), 1.0)
        m[:, :, 0] = np.rint(np.clip(raw[:, :, 0] * share, 0, 255)).astype(np.uint8)
        m[:, :, 1] = green
        m[:, :, 3] = out_a
        m[out_a == 0] = 0
        mask = Image.fromarray(m)
        assert np.array_equal(np.asarray(mask.getchannel("A")), out_a)
        bounds = combined.getchannel("A").getbbox()
        if not (bounds and bounds[0] > 0 and bounds[1] > 0 and bounds[2] < W and bounds[3] < H):
            clipped.append({"key": f["key"], "bounds": list(bounds or []), "canvas": [W, H]})
        combined.save(out_dir / f["image"])
        mask.save(out_dir / f"{f['key']}_m.png")
        # measurements for the validator
        a = body_a.astype(np.float64) / 255.0
        shield_c, shield_n = centroid((raw[:, :, 1] / 255.0) * a)
        spear_c, spear_n = centroid((raw[:, :, 2] / 255.0) * a)
        body_c, _ = centroid(a)
        opaque = np.nonzero(body_a >= 250)
        anyp = np.nonzero(out_a > 0)
        shadow_only = (np.asarray(shadow) > 0) & (body_a == 0)
        rec = dict(f)
        rec.update({
            "mask": f"{f['key']}_m.png", "finished_bounds": list(bounds) if bounds else None,
            "body_bounds": list(beauty.getchannel("A").getbbox() or []),
            "shadow_bounds": list(shadow.getbbox() or []),
            "top_above_pivot_px": int(py_top - opaque[0].min()) if len(opaque[0]) else None,
            "below_pivot_px": int(anyp[0].max() + 1 - py_top) if len(anyp[0]) else None,
            "shadow_alpha_max": int(np.asarray(shadow).max()),
            "shadow_only_pixels": int(shadow_only.sum()),
            "raw_mask_alpha_max_diff": int(np.abs(raw[:, :, 3] - body_a).max()),
            "team_pixels": int((m[:, :, 0] >= 128).sum()),
            "team_on_shadow_only": int((m[:, :, 0][shadow_only] > 0).sum()),
            "shield_px_centroid": shield_c, "shield_px_weight": round(shield_n, 1),
            "spear_px_centroid": spear_c, "spear_px_weight": round(spear_n, 1), "body_px_centroid": body_c,
            "body_finish": bool(args.body_finish)})
        finished.append(rec)
    out = dict(man, frames=finished, finish={"shadow_alpha": sh["alpha"], "supersample": sh["supersample"],
                                             "outline": False, "body_finish": bool(args.body_finish),
                                             "mask_r": "raw team R x body alpha / final alpha",
                                             "mask_g": f"{mk['green_intercept']} + {mk['green_slope_per_px']} x (row - {py_top})"})
    (out_dir / "frames.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (out_dir / "clipping.json").write_text(json.dumps(clipped, indent=1), encoding="utf-8")
    print(f"FINISHED {group}: {len(finished)} frames, {len(clipped)} touching the canvas edge")
    return clipped


def main():
    args = parse()
    clipped = []
    for g in args.groups:
        clipped += finish_group(args, g)
    if clipped:
        for c in clipped[:40]:
            print("  CLIPPED", c)
        print("Re-render with a larger canvas in sprite_config.json; never shrink the model.")
        sys.exit(2)


if __name__ == "__main__":
    main()
