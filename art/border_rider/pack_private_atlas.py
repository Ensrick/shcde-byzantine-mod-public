"""Pack the complete private Border Rider horse/rider layers; never touch stock art.

Run after all five ``render_private_frames.py`` modes have completed. Uses
4096-pixel pages with 2-pixel gutters and Unity bottom-left rect coordinates.
Each private layer gets pageN.png, pageN_m.png, frames.tsv and manifest.json in
the runtime preview format. The horse mask remains neutral; the rider mask
selects the pale skirt and sleeves from the material-ID pass. The packer
validates exact carrier slot coverage, common pivot, alpha bounds and pixel
round-trips. It writes only under _work/private_atlas.

Pass ``--horse-shadowed art/border_rider/_work/private_shadowed/horse`` to pack
the separate, verified ground-shadow pass under the horse layer. The original
transparent beauty frames and all rider images remain unchanged.
"""

import argparse
import json
import math
import statistics
from hashlib import sha256
from pathlib import Path

from PIL import Image

import slot_plan
import team_mask_pixels

HERE = Path(__file__).resolve().parent
RAW = HERE / "_work" / "private_frames"
OUT = HERE / "_work" / "private_atlas"
SHADOWED_HORSE = None
PAGE = 4096
PAD = 2
HEIGHT_ALIGN = 64
SOURCE = {"horse": "body_horse_archer", "rider": "body_horse_archer_top"}
NATIVE_MEDIAN_HEIGHT = {  # CARRIER_HORSE_ARCHER.md; native rects include margin
    ("horse", "ride"): 149, ("horse", "melee"): 158,
    ("horse", "moving_shot"): 121.5, ("horse", "death"): 127.5,
    ("horse", "arrow_death"): 130.5, ("horse", "standing_shot"): 129,
    ("horse", "idle"): 153, ("rider", "ride"): 87,
    ("rider", "melee"): 95, ("rider", "shot"): 74,
    ("rider", "death"): 81, ("rider", "arrow_death"): 79,
    ("rider", "idle"): 80,
}
BLOCK_MODE = {"ride": "mounted", "moving_shot": "mounted",
              "standing_shot": "idle", "idle": "idle",
              "death": "death", "arrow_death": "death_arrow",
              "shot": "actions", "melee": "actions"}


def path_for(entry):
    suffix = "x" if entry["alternate"] else ""
    root = SHADOWED_HORSE if entry["layer"] == "horse" and SHADOWED_HORSE else RAW / entry["layer"]
    return root / f"{SOURCE[entry['layer']]}-{entry['slot']}{suffix}.png"


def layout(items):
    """Assign tight crops to independently bounded pages using deterministic shelves."""
    pages = [[]]
    x = y = PAD
    row_h = 0
    for item in sorted(items, key=lambda i: (-i["height"], -i["width"], i["slot"], i["alternate"])):
        w, h = item["width"], item["height"]
        assert w + 2 * PAD <= PAGE and h + 2 * PAD <= PAGE, item
        if x + w + PAD > PAGE:
            x, y, row_h = PAD, y + row_h + PAD, 0
        if y + h + PAD > PAGE:
            pages.append([])
            x = y = PAD
            row_h = 0
        item["page"] = len(pages) - 1
        item["x"] = x
        item["y"] = y
        pages[-1].append(item)
        x += w + PAD
        row_h = max(row_h, h)
    return pages


def used_page_height(items):
    """Trim unused rows while retaining a gutter and texture-friendly height."""
    used = max(item["y"] + item["height"] for item in items) + PAD
    height = math.ceil(used / HEIGHT_ALIGN) * HEIGHT_ALIGN
    assert 0 < height <= PAGE and height % HEIGHT_ALIGN == 0
    return height


def red_pixel_count(path):
    with Image.open(path) as image:
        return sum(image.getchannel("R").histogram()[1:])


def main():
    global OUT, SHADOWED_HORSE
    parser = argparse.ArgumentParser()
    parser.add_argument("--horse-shadowed", type=Path,
                        help="finished horse PNG folder with all 1552 projected shadows")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    OUT = args.out.resolve()
    SHADOWED_HORSE = args.horse_shadowed.resolve() if args.horse_shadowed else None
    if SHADOWED_HORSE:
        report_path = SHADOWED_HORSE.parent / "finish_report.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        assert report["schema"] == "border_rider_shadow_finish/1" and report["frames"] == 1552
        assert report["alpha"] == 149 and report["supersample"] == 3
        assert len(list(SHADOWED_HORSE.glob("body_horse_archer-*.png"))) == 1552
    slot_plan.validate()
    camera = {}
    for mode in ("mounted", "idle", "death", "death_arrow", "actions"):
        record = json.loads((RAW / f"{mode}.json").read_text(encoding="utf-8"))
        assert record["complete"], f"{mode} did not finish"
        camera[mode] = record
        mask = json.loads((RAW / f"{mode}_mask.json").read_text(encoding="utf-8"))
        assert mask["complete"] and mask["mask_pass"] and mask["mode"] == mode
        for key in ("canvas_px", "px_per_m", "atlas_pixels_per_unit"):
            assert mask[key] == record[key], (mode, key)
        assert all(abs(a - b) < 0.001 for a, b in zip(mask["pivot_px_top_left"],
                                                      record["pivot_px_top_left"])), mode
        assert mask["team_regions"] == {"skirt_faces": 446, "sleeve_faces": 1408}, mode
    assert len({record["px_per_m"] for record in camera.values()}) == 1
    assert len({record["atlas_pixels_per_unit"] for record in camera.values()}) == 1
    assert all(record["canvas_px"] == ([512, 512] if mode in ("death", "death_arrow") else [256, 256])
               for mode, record in camera.items())
    offsets = {(round(record["pivot_px_top_left"][0] - record["canvas_px"][0] / 2),
                round(record["pivot_px_top_left"][1] - record["canvas_px"][1] / 2))
               for record in camera.values()}
    assert len(offsets) == 1, f"render cameras no longer share one world-ground anchor: {offsets}"
    ppm = camera["mounted"]["px_per_m"]
    ppu = camera["mounted"]["atlas_pixels_per_unit"]
    assert ppu == 64

    entries = list(slot_plan.entries())
    assert len(entries) == 2848
    items_by_layer = {"horse": [], "rider": []}
    clipping = []
    native_stats = {}
    for entry in entries:
        source = path_for(entry)
        assert source.is_file(), f"missing carrier frame: {source}"
        mode = BLOCK_MODE[entry["block"]]
        width, height = camera[mode]["canvas_px"]
        with Image.open(source) as img:
            assert img.size == (width, height), (source, img.size)
            box = img.convert("RGBA").getchannel("A").getbbox()
        assert box is not None, f"empty carrier frame: {source}"
        left, top, right, bottom = box
        if left <= 0 or top <= 0 or right >= width or bottom >= height:
            clipping.append(str(source))
        item = dict(entry, source=str(source.relative_to(HERE)), box=box,
                    camera_mode=mode,
                    width=right - left, height=bottom - top)
        items_by_layer[entry["layer"]].append(item)
        native_stats.setdefault((entry["layer"], entry["block"]), []).append(item["height"])
    assert not clipping, f"{len(clipping)} sprites reach canvas edge; first: {clipping[:5]}"

    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    page_info = []
    for layer in ("horse", "rider"):
        layer_out = OUT / layer
        layer_out.mkdir(parents=True, exist_ok=True)
        pages = layout(items_by_layer[layer])
        for page_num, page_items in enumerate(pages):
            page_h = used_page_height(page_items)
            canvas = Image.new("RGBA", (PAGE, page_h))
            mask_canvas = Image.new("RGBA", (PAGE, page_h))
            for item in page_items:
                source = HERE / item["source"]
                with Image.open(source) as img:
                    crop = img.convert("RGBA").crop(item["box"])
                assert crop.size == (item["width"], item["height"])
                canvas.paste(crop, (item["x"], item["y"]))
                if layer == "rider":
                    raw_path = source.with_name(source.stem + "_m.png")
                    assert raw_path.is_file(), f"missing rider cloth ID: {raw_path}"
                    with Image.open(raw_path) as image:
                        assert image.size == tuple(camera[item["camera_mode"]]["canvas_px"])
                        raw_crop = image.convert("RGBA").crop(item["box"])
                    mask_crop = team_mask_pixels.from_id(crop, raw_crop)
                    assert mask_crop.getchannel("R").getbbox() is not None, raw_path
                else:
                    mask_crop = Image.new("RGBA", crop.size)
                    mask_crop.putalpha(crop.getchannel("A"))
                mask_canvas.paste(mask_crop, (item["x"], item["y"]))
                left, top, _right, bottom = item["box"]
                frame_pivot_x, frame_pivot_y = camera[item["camera_mode"]]["pivot_px_top_left"]
                px, py = frame_pivot_x - left, bottom - frame_pivot_y
                records.append({"layer": layer, "name": f"{SOURCE[layer]}-{item['slot']}{'x' if item['alternate'] else ''}",
                                "slot": item["slot"], "alternate": item["alternate"], "block": item["block"],
                                "facing": item["facing"], "phase": item["phase"], "source_sample": item["source_sample"],
                                "page": page_num, "rect": {"x": item["x"], "y": page_h - item["y"] - item["height"],
                                                           "w": item["width"], "h": item["height"]},
                                "pivot_px": {"x": px, "y": py},
                                "pivot": {"x": px / item["width"], "y": py / item["height"]}})
            filename = f"page{page_num}.png"
            mask_filename = f"page{page_num}_m.png"
            canvas.save(layer_out / filename, compress_level=4)
            mask_canvas.save(layer_out / mask_filename, compress_level=4)
            colour_path, mask_path = layer_out / filename, layer_out / mask_filename
            if layer == "horse":
                assert mask_canvas.getchannel("R").getbbox() is None, "horse coat must remain neutral"
            else:
                assert mask_canvas.getchannel("R").getbbox() is not None, "missing rider team cloth"
            with Image.open(colour_path) as saved_colour, Image.open(mask_path) as saved_mask:
                assert saved_colour.size == saved_mask.size == (PAGE, page_h)
                saved_colour.verify()
                saved_mask.verify()
            with Image.open(colour_path) as colour_file, Image.open(mask_path) as mask_file:
                saved_colour = colour_file.convert("RGBA")
                saved_mask = mask_file.convert("RGBA")
                assert (saved_mask.getchannel("R").getbbox() is None) == (layer == "horse")
                for item in page_items:
                    box = (item["x"], item["y"], item["x"] + item["width"], item["y"] + item["height"])
                    with Image.open(HERE / item["source"]) as source:
                        expected = source.convert("RGBA").crop(item["box"])
                    assert saved_colour.crop(box).tobytes() == expected.tobytes(), item["source"]
                    assert saved_mask.crop(box).getchannel("A").tobytes() == expected.getchannel("A").tobytes()
                    if layer == "rider":
                        raw_path = (HERE / item["source"]).with_name(Path(item["source"]).stem + "_m.png")
                        with Image.open(raw_path) as raw:
                            expected_mask = team_mask_pixels.from_id(expected, raw.convert("RGBA").crop(item["box"]))
                        assert saved_mask.crop(box).tobytes() == expected_mask.tobytes()
                    else:
                        assert saved_mask.crop(box).getchannel("R").getbbox() is None
            page_info.append({"layer": layer, "page": page_num, "path": f"{layer}/{filename}",
                              "mask": f"{layer}/{mask_filename}",
                              "colour_sha256": sha256(colour_path.read_bytes()).hexdigest().upper(),
                              "mask_sha256": sha256(mask_path.read_bytes()).hexdigest().upper(),
                              "size": [PAGE, page_h], "frames": len(page_items)})
            print("## packed", layer, filename, len(page_items), "frames", f"{PAGE}x{page_h}", flush=True)
        layer_records = sorted((r for r in records if r["layer"] == layer),
                               key=lambda r: (r["slot"], r["alternate"]))
        assert len(layer_records) == (1552 if layer == "horse" else 1296)
        lines = ["slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu"]
        for record in layer_records:
            r = record["rect"]
            lines.append("\t".join(str(v) for v in
                (record["slot"], int(record["alternate"]), record["page"],
                 r["x"], r["y"], r["w"], r["h"],
                 format(record["pivot"]["x"], ".9g"), format(record["pivot"]["y"], ".9g"), ppu)))
        # write_text translates newlines on Windows; manifests hash exact TSV bytes.
        (layer_out / "frames.tsv").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
        block_counts = {}
        for record in layer_records:
            block_counts[record["block"]] = block_counts.get(record["block"], 0) + 1
        manifest_pages = [{"name": Path(info["path"]).name, "mask": Path(info["mask"]).name,
                           "width": info["size"][0], "height": info["size"][1],
                           "sha256": info["colour_sha256"], "maskSha256": info["mask_sha256"]}
                          for info in page_info if info["layer"] == layer]
        (layer_out / "manifest.json").write_bytes(json.dumps({
            "schema": "byzantine_preview_assets/1", "unit": "BorderRider", "file": SOURCE[layer],
            "frames": len(layer_records),
            "normal": sum(not row["alternate"] for row in layer_records),
            "alternate": sum(row["alternate"] for row in layer_records),
            "pages": manifest_pages,
            "framesSha256": sha256((layer_out / "frames.tsv").read_bytes()).hexdigest().upper(),
            "teamColour": "pale tunic skirt and cloth sleeves; geometry-selected rough candidate" if layer == "rider" else
                          "none (mask red zeroed; rough candidate)",
            "teamMaskStrength": team_mask_pixels.STRENGTH if layer == "rider" else 0.0,
            "teamMaskRedPixels": sum(red_pixel_count(OUT / info["mask"])
                                      for info in page_info if info["layer"] == layer) if layer == "rider" else 0,
            "spriteScale": 1.0,
            "source": {"builder": "art/border_rider/render_private_frames.py",
                       "body": "art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"},
            "shadow": {"method": "posed mesh projected onto ground; black alpha 149/255; 3x union raster"
                       if SHADOWED_HORSE and layer == "horse" else "none"},
            "framesFrom": dict(sorted(block_counts.items())), "replacements": [],
            "roundTrip": "every source crop re-read identical from composed pages",
            "provisional": True, "installed": False}, indent=1).encode("utf-8"))

    names = {(r["layer"], r["slot"], r["alternate"]) for r in records}
    assert len(names) == len(entries)
    comparison = {}
    for key, heights in sorted(native_stats.items()):
        native = NATIVE_MEDIAN_HEIGHT[key]
        median = statistics.median(heights)
        comparison[f"{key[0]}:{key[1]}"] = {"ours_tight_median_px": median,
                                             "native_rect_median_px": native,
                                             "ratio": round(median / native, 3),
                                             "min_px": min(heights), "max_px": max(heights)}
    index = {"schema": "border_rider_private_atlas/1", "provisional": True,
             "carrier": "Horse Archer; byzantine:border_rider, not installed",
             "slot_count": {"horse": 1552, "rider": 1296},
             "pixelsPerUnit": ppu, "render_px_per_m": ppm,
             "render_modes": {mode: {"canvas_px": record["canvas_px"],
                                       "ground_pivot_px_top_left": record["pivot_px_top_left"]}
                              for mode, record in camera.items()},
             "rect_origin": "bottom-left (Unity)", "pages": page_info,
             "sprites": sorted(records, key=lambda r: (r["layer"], r["slot"], r["alternate"])),
             "native_height_comparison": comparison,
             "team_masks": "rider pale skirt and sleeves, geometry-selected at 0.76 strength; horse neutral",
             "horse_shadow": "posed-mesh ground silhouette, 149/255 black on horse layer"
                             if SHADOWED_HORSE else "none"}
    (OUT / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    print("## PASS exact slots, fixed integer pivot, alpha bounds and pixel round-trips", flush=True)
    for name, values in comparison.items():
        print(name, values, flush=True)


if __name__ == "__main__":
    main()
