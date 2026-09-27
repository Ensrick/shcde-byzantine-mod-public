"""Validate generated Kenchoo albedos against the original private UV image."""

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ROOT = HERE / "_work/textures"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    if manifest["schema"] != "kenchoo_uv_coats/1":
        raise RuntimeError("Unknown Kenchoo texture manifest")
    source_path = REPO / manifest["sourceAlbedo"]
    if sha(source_path) != manifest["sourceSha256"]:
        raise RuntimeError("Kenchoo source albedo changed")
    extracted_path = REPO / manifest["extractedSource"]
    if sha(extracted_path) != manifest["extractedSha256"]:
        raise RuntimeError("Kenchoo extracted archive albedo changed")
    source = np.asarray(Image.open(source_path).convert("RGB"))
    extracted = np.asarray(Image.open(extracted_path).convert("RGB"))
    if not np.array_equal(source, extracted[::-1]):
        raise RuntimeError("Blender packed albedo is not the expected vertical flip")
    semantic = np.asarray(Image.open(ROOT / "semantic_uv_mask.png").convert("RGB"))
    if source.shape != (1024, 1024, 3) or semantic.shape != source.shape:
        raise RuntimeError("Unexpected Kenchoo texture/mask dimensions")
    outside = semantic[:, :, 0] == 0
    yy, xx = np.ogrid[:1024, :1024]
    eye_island = ((xx - 97.0) / 60.0) ** 2 + ((yy - 935.0) / 61.0) ** 2 < 1.0
    means = {}
    sample = (semantic[:, :, 0] > 245) & (np.mean(source, axis=2) > 35) & ~eye_island
    if sample.sum() < 100000:
        raise RuntimeError("Insufficient visible body UV samples")
    for name, entry in manifest["coats"].items():
        path = ROOT / entry["filename"]
        if sha(path) != entry["sha256"]:
            raise RuntimeError(f"Kenchoo {name} albedo changed")
        if name == "Bay" and (sha(path) != sha(source_path) or entry["changedRgbPixels"] != 0):
            raise RuntimeError("Bay must exactly match the original Kenchoo source albedo")
        image = np.asarray(Image.open(path).convert("RGB"))
        if not np.array_equal(image[outside], source[outside]):
            raise RuntimeError(f"Kenchoo {name} changed pixels outside the horse UV")
        if not np.array_equal(image[eye_island], source[eye_island]):
            raise RuntimeError(f"Kenchoo {name} changed the eye island")
        means[name] = np.mean(image[sample], axis=0)
        print(f"{name}: mean visible-body RGB {np.rint(means[name]).astype(int).tolist()}")
    for first in means:
        for second in means:
            if first >= second:
                continue
            if np.linalg.norm(means[first] - means[second]) < 10:
                raise RuntimeError(f"Coats {first}/{second} are not sufficiently distinct")
    print("Kenchoo albedos retain eye island and every pixel outside the horse UV; four coats distinct")


if __name__ == "__main__":
    main()
