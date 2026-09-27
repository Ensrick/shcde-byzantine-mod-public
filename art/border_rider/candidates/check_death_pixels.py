"""Check every isolated Border Rider death frame before candidate atlas packing.

This is a read-only Pillow check, so it can run while the game is open. It
requires both death modes and their rider-only ID masks to have been rendered
in ``_work/death_polish/private_frames`` first.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
RAW = HERE / "_work" / "death_polish" / "private_frames"
MODES = {"death": 560, "death_arrow": 752}
LAYERS = {"horse": "body_horse_archer", "rider": "body_horse_archer_top"}
SIZE = (512, 512)


def metadata(mode, mask):
    path = RAW / f"{mode}{'_mask' if mask else ''}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["complete"] and data["mode"] == mode and data["mask_pass"] == mask, path
    assert data["canvas_px"] == list(SIZE), path
    assert abs(data["pivot_px_top_left"][0] - 256) < 0.02, path
    assert abs(data["pivot_px_top_left"][1] - 313) < 0.02, path
    return data


def frame(layer, slot, mask=False):
    suffix = "_m" if mask else ""
    path = RAW / layer / f"{LAYERS[layer]}-{slot}{suffix}.png"
    with Image.open(path) as source:
        image = source.convert("RGBA")
    assert image.size == SIZE, path
    alpha = image.getchannel("A")
    assert alpha.getbbox() is not None, f"empty frame: {path}"
    return image, alpha


def main():
    count = 0
    mask_red = 0
    for mode, start in MODES.items():
        beauty_meta = metadata(mode, False)
        mask_meta = metadata(mode, True)
        assert beauty_meta["pivot_px_top_left"] == mask_meta["pivot_px_top_left"], mode
        assert beauty_meta["written"] == 384 and mask_meta["written"] == 192, mode
        for slot in range(start, start + 24 * 8):
            _horse, horse_alpha = frame("horse", slot)
            rider, rider_alpha = frame("rider", slot)
            id_pass, id_alpha = frame("rider", slot, mask=True)
            assert rider_alpha.tobytes() == id_alpha.tobytes(), f"mask silhouette drift at {mode}/{slot}"
            assert horse_alpha.getbbox() and rider_alpha.getbbox(), slot
            mask_red += int(np.count_nonzero(np.asarray(id_pass.getchannel("R")) > 32))
            count += 1
    assert mask_red > 0, "team-cloth ID pass is empty"
    report = {"schema": "border_rider_death_pixel_check/1", "checked_slots": count,
              "checked_images": count * 3, "team_id_pixels": mask_red,
              "canvas_px": list(SIZE), "pivot_px_top_left": [256, 313]}
    destination = RAW.parent / "death_pixel_check.json"
    destination.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"PASS: {count} death slots / {count * 3} frames, alpha and mask silhouettes match; {destination}")


if __name__ == "__main__":
    main()
