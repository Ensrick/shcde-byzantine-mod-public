"""Composite a posed-mesh ground shadow beneath Border Rider's existing horse frames.

The beauty renders and rider layer are never changed. ``render_shadow_geometry.py``
provides one projected-triangle NPZ for each horse frame; this script rasterises
the triangle union at 3x, matching the Hoplite/Ranger shadow treatment, and
writes a separate shadowed horse-frame set for ``pack_private_atlas.py``.

    py -3 art/border_rider/finish_private_shadows.py --limit 3
    py -3 art/border_rider/finish_private_shadows.py
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "_work" / "private_frames" / "horse"
GEOMETRY = HERE / "_work" / "private_frames" / "shadow"
OUTPUT = HERE / "_work" / "private_shadowed" / "horse"
ALPHA = 149
SUPERSAMPLE = 3


def coverage(points, triangles, size):
    width, height = size
    image = Image.new("L", (width * SUPERSAMPLE, height * SUPERSAMPLE))
    draw = ImageDraw.Draw(image)
    pixels = points * SUPERSAMPLE - 0.5
    for a, b, c in triangles:
        draw.polygon((tuple(pixels[a]), tuple(pixels[b]), tuple(pixels[c])), fill=255)
    return image.resize(size, Image.Resampling.LANCZOS)


def finish(source, geometry, destination):
    with Image.open(source) as image:
        body = image.convert("RGBA")
    with np.load(geometry) as shape:
        points = shape["pts32"].astype(np.float64) / 32.0
        triangles = shape["triangles"].astype(np.int32)
    if points.ndim != 2 or points.shape[1] != 2 or triangles.ndim != 2 or triangles.shape[1] != 3:
        raise ValueError(f"Invalid shadow geometry shape: {geometry}")
    if len(points) == 0 or len(triangles) == 0 or triangles.min() < 0 or triangles.max() >= len(points):
        raise ValueError(f"Empty or out-of-range shadow geometry: {geometry}")
    shadow = coverage(points, triangles, body.size).point(lambda value: round(value * ALPHA / 255))
    under = Image.new("RGBA", body.size, (0, 0, 0, 0))
    under.putalpha(shadow)
    result = Image.alpha_composite(under, body)
    bounds = result.getchannel("A").getbbox()
    width, height = body.size
    if not bounds or bounds[0] <= 0 or bounds[1] <= 0 or bounds[2] >= width or bounds[3] >= height:
        raise ValueError(f"Shadow or body reaches the sprite canvas edge: {source.name}: {bounds}")
    body_alpha = np.asarray(body.getchannel("A"))
    shadow_alpha = np.asarray(shadow)
    shadow_only = int(np.count_nonzero((body_alpha == 0) & (shadow_alpha > 0)))
    destination.parent.mkdir(parents=True, exist_ok=True)
    result.save(destination, compress_level=4)
    return {"frame": source.name, "size": list(body.size), "body_bounds": list(body.getchannel("A").getbbox()),
            "shadow_bounds": list(shadow.getbbox() or ()), "finished_bounds": list(bounds),
            "shadow_only_pixels": shadow_only, "geometry_vertices": int(len(points)),
            "geometry_triangles": int(len(triangles))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--geometry", type=Path, default=GEOMETRY)
    parser.add_argument("--out", type=Path,
                        help="finished horse PNG directory (smoke defaults to a separate folder)")
    parser.add_argument("--limit", type=int, default=0, help="small smoke render only; 0 = all 1552 horse slots")
    parser.add_argument("--names", nargs="*", help="specific PNG basenames for a smoke review")
    args = parser.parse_args()
    destination = args.out or (HERE / "_work" / "private_shadow_smoke" / "horse"
                               if args.limit or args.names else OUTPUT)
    sources = sorted(args.source.glob("body_horse_archer-*.png"))
    if args.names:
        sources = [args.source / name for name in args.names]
        if any(not source.is_file() for source in sources):
            raise FileNotFoundError("One or more --names are absent from the horse source folder")
    elif args.limit:
        sources = sources[:args.limit]
    elif len(sources) != 1552:
        raise ValueError(f"Expected 1552 complete horse frames, found {len(sources)}")
    records = []
    for index, source in enumerate(sources, 1):
        sidecar = args.geometry / f"{source.stem}.shadow.npz"
        if not sidecar.is_file():
            raise FileNotFoundError(sidecar)
        records.append(finish(source, sidecar, destination / source.name))
        if index % 128 == 0:
            print(f"Finished {index}/{len(sources)} horse shadows", flush=True)
    report = {"schema": "border_rider_shadow_finish/1", "source": str(args.source),
              "geometry": str(args.geometry), "output": str(destination), "frames": len(records),
              "alpha": ALPHA, "supersample": SUPERSAMPLE,
              "min_shadow_only_pixels": min(row["shadow_only_pixels"] for row in records),
              "records": records}
    destination.mkdir(parents=True, exist_ok=True)
    (destination.parent / "finish_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"PASS {len(records)} shadowed horse frames; minimum shadow-only pixels "
          f"{report['min_shadow_only_pixels']}; originals untouched", flush=True)


if __name__ == "__main__":
    main()
