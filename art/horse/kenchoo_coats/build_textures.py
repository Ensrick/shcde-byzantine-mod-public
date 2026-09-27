"""Build four albedo-only Kenchoo horse coats from the unchanged source UV.

The body albedo is exported from the Blender proof's packed `horse` image by
`export_uv.py`. It is an exact vertical flip of `horse_2.png` extracted from
the author's archive: that flip is necessary for the proof material's UVs.
No imported eye, normal, gear or armor texture is edited. UV occupancy and
anatomical classes come from the actual proof body's UVMap and weights.
"""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SOURCE = HERE / "_work/textures/kenchoo_source_packed.png"
EXTRACTED = REPO / "art/horse/candidates/kenchoo_body/_work/source/textures/horse_2.png"
PROOF = REPO / "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend"
TRIANGLES = HERE / "_work/uv_triangles.npz"
OUT = HERE / "_work/textures"
COATS = {
    "Bay": ((0.41, 0.265, 0.145), (0.115, 0.110, 0.100)),
    "Black": ((0.185, 0.185, 0.180), (0.125, 0.125, 0.125)),
    "IronGrey": ((0.385, 0.405, 0.425), (0.220, 0.235, 0.245)),
    "Chestnut": ((0.490, 0.290, 0.185), None),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def smoothstep(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def uv_masks(shape, triangles, lower, head):
    """Rasterize the original UV triangles, with deterministic 2x edge coverage."""
    h, w = shape
    scale = 2
    layers = [Image.new("L", (w * scale, h * scale)) for _ in range(3)]
    draws = [ImageDraw.Draw(layer) for layer in layers]
    for tri, leg, face in zip(triangles, lower, head):
        xy = [(round(float(u) * w * scale), round((1.0 - float(v)) * h * scale))
              for u, v in tri]
        draws[0].polygon(xy, fill=255)
        if leg:
            draws[1].polygon(xy, fill=255)
        if face:
            draws[2].polygon(xy, fill=255)
    return [np.asarray(layer.resize((w, h), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
            for layer in layers]


def build(source, uv, output):
    with np.load(uv) as mesh:
        source_proof = str(mesh["proof_sha256"])
        if source_proof != sha(PROOF):
            raise RuntimeError("UV export is stale for the current Kenchoo proof; rerun export_uv.py")
        tris, lower, head = mesh["triangles"], mesh["lower"], mesh["head"]
        if tris.shape != (13443, 3, 2) or lower.shape != (13443,) or head.shape != (13443,):
            raise RuntimeError("Unexpected Kenchoo UV export shape")
        with Image.open(source) as img:
            original = np.asarray(img.convert("RGB"), dtype=np.uint8)
    if original.shape != (1024, 1024, 3):
        raise RuntimeError(f"Unexpected Kenchoo albedo size {original.shape}")
    with Image.open(EXTRACTED) as image:
        extracted = np.asarray(image.convert("RGB"), dtype=np.uint8)
    if not np.array_equal(original, extracted[::-1]):
        raise RuntimeError("Proof's packed body albedo is not the expected vertical flip of the extracted source")
    body, leg, face = uv_masks(original.shape[:2], tris, lower, head)
    rgb = original.astype(np.float32) / 255.0
    lum = np.sum(rgb * np.array([0.2126, 0.7152, 0.0722], np.float32), axis=2)
    # The source has dark mane/tail/nostril/hoof pixels, white facial/leg markings,
    # and unpainted black UV background. Warm chroma identifies the reddish fur.
    warm = smoothstep(0.035, 0.110, rgb[..., 0] - rgb[..., 1]) * \
           smoothstep(0.015, 0.065, rgb[..., 1] - rgb[..., 2]) * \
           smoothstep(0.065, 0.150, lum)
    reference = float(np.median(lum[body * warm > 0.85]))
    if not 0.20 < reference < 0.55 or float(np.mean(body)) < 0.45:
        raise RuntimeError(f"Unexpected UV/fur coverage: reference={reference}, body={np.mean(body)}")
    # Retain microscopic albedo texture and darker muscle definition while
    # assigning each coat a distinct neutral/black/warm hue.
    texture = np.clip((lum / reference) ** 0.92, 0.18, 1.90)
    # All visible body texels, including neutral highlights, must follow the
    # new coat. Selecting only source-orange texels leaves jagged orange islands
    # across a grey or black horse. Keep the near-black mane/tail and the eye
    # image at the upper left of the source texture.
    fur = body * smoothstep(0.075, 0.155, lum)
    yy, xx = np.ogrid[:1024, :1024]
    eye_island = ((xx - 97.0) / 60.0) ** 2 + ((yy - 935.0) / 61.0) ** 2 < 1.0
    fur[eye_island] = 0.0
    output.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.rint(np.stack((body, leg, face), 2) * 255).astype(np.uint8), "RGB").save(
        output / "semantic_uv_mask.png")
    manifest = {"schema": "kenchoo_uv_coats/1", "sourceAlbedo": source.relative_to(REPO).as_posix(),
                "sourceSha256": sha(source), "extractedSource": EXTRACTED.relative_to(REPO).as_posix(),
                "extractedSha256": sha(EXTRACTED), "proofSha256": sha(PROOF),
                "uvTriangles": len(tris), "textureSize": [1024, 1024],
                "referenceFurLuminance": reference, "coats": {}}
    for name, (main, low) in COATS.items():
        dst = output / f"kenchoo_{name.lower()}.png"
        if name == "Bay":
            # The Kenchoo proof is already a bay horse. Keep its packed PNG
            # byte-identical so the base/editor ghost cannot shift colour when
            # the saved four-card coat bag selects Bay.
            shutil.copyfile(source, dst)
            manifest["coats"][name] = {"filename": dst.name, "sha256": sha(dst),
                                        "changedRgbPixels": 0}
            continue
        coat_texture = texture
        weight = fur.copy()
        if name == "IronGrey":
            # The source's pale markings and deep shadow islands become a
            # zebra-like pattern on grey at sprite size. Keep its fine detail
            # but compress extreme albedo values into a plausible iron coat.
            coat_texture = np.clip((lum / reference) ** 0.50, 0.65, 1.40)
            weight = body * smoothstep(0.045, 0.095, lum)
            weight[eye_island] = 0.0
        elif name == "Chestnut":
            coat_texture = np.clip((lum / reference) ** 0.72, 0.40, 1.65)
        target = np.asarray(main, dtype=np.float32)[None, None, :] * coat_texture[..., None]
        if name == "Chestnut":
            # White lower-leg markings are plausible on a chestnut, unlike the
            # Bay's deliberately dark points. Keep those source markings only.
            neutral_bright = smoothstep(0.50, 0.70, lum) * \
                             (1.0 - smoothstep(0.13, 0.23, np.max(rgb, 2) - np.min(rgb, 2)))
            weight *= 1.0 - leg * neutral_bright
        if low is not None:
            lower_target = np.asarray(low, dtype=np.float32)[None, None, :] * \
                           np.clip((lum / reference) ** 0.50, 0.55, 1.50)[..., None]
            leg_weight = leg * smoothstep(0.045, 0.12, lum)
            target = target * (1 - leg_weight[..., None]) + lower_target * leg_weight[..., None]
            weight = np.maximum(weight, leg_weight)
        out = rgb * (1 - weight[..., None]) + np.clip(target, 0, 1) * weight[..., None]
        pixels = np.rint(np.clip(out, 0, 1) * 255).astype(np.uint8)
        # A float round trip can change a handful of source pixels by 1–2
        # levels even when their blend weight is zero. Keep the eye island and
        # every non-body texel byte-for-byte identical to the imported albedo.
        pixels[body == 0] = original[body == 0]
        pixels[eye_island] = original[eye_island]
        Image.fromarray(pixels, "RGB").save(dst)
        manifest["coats"][name] = {"filename": dst.name, "sha256": sha(dst),
                                    "changedRgbPixels": int(np.count_nonzero(np.any(
                                        np.asarray(Image.open(dst)) != original, axis=2)))}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"source": str(source), "referenceFurLuminance": reference,
                      "coats": manifest["coats"]}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--uv", type=Path, default=TRIANGLES)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    build(args.source.resolve(), args.uv.resolve(), args.out.resolve())


if __name__ == "__main__":
    main()
