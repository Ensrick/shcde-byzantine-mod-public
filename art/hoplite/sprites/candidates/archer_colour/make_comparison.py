"""Compare installed Hoplite team colours with extracted vanilla Archer pixels.

Reads the existing local extraction, the finished Hoplite frames, and the
installed manifest. Writes only ignored review images/metrics; no game write.
The shield-darkened image is a postprocess *prediction*, not a Blender render.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


REPO = Path(__file__).resolve().parents[5]
DEFAULT_ARCHER = REPO.parent / "ranger-sprite-prototype" / "output" / "color-detail-review" / "native-military"
DEFAULT_HOPLITE = REPO / "runtime" / "preview" / "out" / "hoplite_team_colour"
DEFAULT_INSTALLED = (Path("C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition") /
                     "BepInEx/plugins/ByzantinePreview/units/Hoplite/body_pikeman")
PALETTE = {
    "red": (0.800, 0.109, 0.219),
    "blue": (0.058, 0.572, 0.831),
    "yellow": (1.000, 0.823, 0.137),
    "green": (0.301, 0.831, 0.129),
}
LUMA = np.array((0.2126, 0.7152, 0.0722), dtype=np.float64)
CURRENT_MASK = 0.76
PROPOSED_SHIELD_RGB = 0.64
FACINGS = (3, 5)  # front and left: face and shield paint are both visible
TILE = (154, 170)
GROUND = (77, 149)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float64)


def shader(colour, mask_red, team):
    """Installed Unlit/TeamColour RGB equation; alpha stays in the source."""
    out = colour.copy()
    red = np.clip(mask_red, 0, 255)[:, :, None] / 255.0
    out[:, :, :3] = np.rint(colour[:, :, :3] * ((1.0 - red) + red * np.asarray(team)))
    return out.astype(np.uint8)


def metric(colour, mask_red, rgb):
    chosen = (colour[:, :, 3] >= 220) & (mask_red >= 128)
    luma = rgb[:, :, :3].astype(np.float64) @ LUMA
    chroma = np.ptp(rgb[:, :, :3].astype(np.float64), axis=2)
    return luma[chosen], chroma[chosen], int(chosen.sum())


def make_tile(sprite, pivot, *, hoplite):
    image = Image.fromarray(sprite, "RGBA")
    if hoplite:
        image = image.resize((round(image.width * 0.9), round(image.height * 0.9)), Image.Resampling.NEAREST)
        pivot = (pivot[0] * 0.9, pivot[1] * 0.9)
    dx, dy = round(GROUND[0] - pivot[0]), round(GROUND[1] - pivot[1])
    tile = Image.new("RGBA", TILE, (103, 95, 83, 255))
    left, top = max(0, -dx), max(0, -dy)
    right = min(image.width, TILE[0] - dx)
    bottom = min(image.height, TILE[1] - dy)
    if right > left and bottom > top:
        tile.alpha_composite(image.crop((left, top, right, bottom)), (dx + left, dy + top))
    return tile.convert("RGB")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archer", type=Path, default=DEFAULT_ARCHER,
                   help="read-only original body_archer-0..7 and masks extracted from resources.assets")
    p.add_argument("--hoplite", type=Path, default=DEFAULT_HOPLITE)
    p.add_argument("--installed", type=Path, default=DEFAULT_INSTALLED)
    p.add_argument("--candidate", type=Path,
                   help="optional isolated recolour output; prove the preview equals its actual finished frames")
    p.add_argument("--out", type=Path, default=DEFAULT_HOPLITE / "archer_colour_review")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    installed_manifest = args.installed / "manifest.json"
    staged_manifest = args.hoplite / "units" / "Hoplite" / "body_pikeman" / "manifest.json"
    if sha256(installed_manifest) != sha256(staged_manifest):
        raise ValueError("installed and staged Hoplite manifests differ; do not compare stale source frames")
    manifest = json.loads(staged_manifest.read_text(encoding="utf-8"))
    if manifest["teamMaskStrength"] != CURRENT_MASK or manifest["spriteScale"] != 0.9:
        raise ValueError("the expected installed 0.76/0.90 Hoplite atlas is not present")

    # Prove the finished 255-red source mask is *not* already attenuated.
    # The installed page must be the one 0.76 application, pixel for pixel.
    with (args.installed / "frames.tsv").open(newline="", encoding="utf-8") as stream:
        frame_row = next(row for row in csv.DictReader(stream, delimiter="\t")
                         if row["slot"] == "3" and row["alt"] == "0")
    check_source = rgba(args.hoplite / "frames" / "walk" / "walk_p00_f3_m.png")
    source_meta = json.loads((args.hoplite / "frames" / "walk" / "frames.json").read_text(encoding="utf-8"))
    frame_meta = next(row for row in source_meta["frames"] if row["key"] == "walk_p00_f3")
    left, top, right, bottom = frame_meta["finished_bounds"]
    page = rgba(args.installed / f"page{frame_row['page']}_m.png")
    x, y, w, h = (int(frame_row[key]) for key in ("x", "y", "w", "h"))
    y_top = page.shape[0] - y - h
    if (w, h) != (right - left, bottom - top) or not np.array_equal(
            page[y_top:y_top+h, x:x+w, 0],
            np.rint(check_source[top:bottom, left:right, 0] * CURRENT_MASK)):
        raise ValueError("finished source R is already attenuated or differs from installed page")

    archer_meta = json.loads((args.archer.parent / "native-military-metadata.json").read_text(encoding="utf-8"))
    archer_records = {r["facing"]: r for r in archer_meta["sprites"] if r["group"] == "body_archer"}
    if set(archer_records) != set(range(8)):
        raise ValueError("all eight vanilla Archer facings are required")
    original = {}
    for facing in range(8):
        c = rgba(args.archer / f"body_archer-{facing}.png")
        m = rgba(args.archer / f"body_archer-{facing}_m.png")
        h = rgba(args.hoplite / "frames" / "walk" / f"walk_p00_f{facing}.png")
        hm = rgba(args.hoplite / "frames" / "walk" / f"walk_p00_f{facing}_m.png")
        raw = rgba(args.hoplite / "raw" / "walk" / f"walk_p00_f{facing}_raw_m.png")
        if c.shape != m.shape or h.shape != hm.shape or h.shape != raw.shape:
            raise ValueError(f"colour/mask dimensions differ at facing {facing}")
        if h.shape[:2] != (384, 384):
            raise ValueError("Hoplite's fixed 384-pixel canvas changed")
        original[facing] = c, m, h, hm, raw

    columns = ("Vanilla Archer", "Installed Hoplite", "Full R mask only", "Full R + shield 0.64x")
    rows = [(team, facing) for team in PALETTE for facing in FACINGS]
    left, header, label_h = 68, 52, 22
    sheet = Image.new("RGB", (left + 4 * TILE[0], header + len(rows) * (TILE[1] + label_h)), (42, 40, 38))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    draw.text((8, 6), "Actual native Archer vs installed Hoplite vs two colour-only predictions", fill="white", font=font)
    draw.text((8, 21), "1 output pixel = 1 game pixel; Hoplite uses point-filtered 0.90 world scale", fill="white", font=font)
    for column, label in enumerate(columns):
        draw.text((left + column * TILE[0] + 2, 39), label, fill="white", font=font)

    stats = {team: {label: {"luma": [], "chroma": [], "pixels": 0} for label in columns}
             for team in PALETTE}
    for team_name, team_rgb in PALETTE.items():
        for facing in range(8):
            ac, am, hc, hm, raw = original[facing]
            current_red = np.rint(hm[:, :, 0] * CURRENT_MASK)
            full_red = hm[:, :, 0]
            # Raw mask G marks the shield; intersect with team R so metal/back stay unchanged.
            shield_weight = (raw[:, :, 1] / 255.0) * (hm[:, :, 0] / 255.0)
            darker = hc.copy()
            darker[:, :, :3] = np.rint(
                darker[:, :, :3] * (1.0 - (1.0 - PROPOSED_SHIELD_RGB) * shield_weight[:, :, None])
            )
            if args.candidate is not None:
                actual = rgba(args.candidate / "frames" / "walk" / f"walk_p00_f{facing}.png")
                if not np.array_equal(actual, darker.astype(np.uint8)):
                    raise ValueError(f"candidate walk facing {facing} differs from preview prediction")
            combos = ((ac, am[:, :, 0], shader(ac, am[:, :, 0], team_rgb)),
                      (hc, current_red, shader(hc, current_red, team_rgb)),
                      (hc, full_red, shader(hc, full_red, team_rgb)),
                      (darker, full_red, shader(darker, full_red, team_rgb)))
            for label, (source, mask_red, tinted) in zip(columns, combos):
                luma, chroma, count = metric(source, mask_red, tinted)
                item = stats[team_name][label]
                item["luma"].extend(luma.tolist())
                item["chroma"].extend(chroma.tolist())
                item["pixels"] += count
            if facing not in FACINGS:
                continue
            row = rows.index((team_name, facing))
            y = header + row * (TILE[1] + label_h)
            draw.text((4, y + 4), f"{team_name} f{facing}", fill="white", font=font)
            for col, (_source, _mask, tinted) in enumerate(combos):
                if col == 0:
                    rec = archer_records[facing]
                    pivot = (rec["pivot"]["x"] * tinted.shape[1],
                             tinted.shape[0] * (1.0 - rec["pivot"]["y"]))
                else:
                    pivot = (192, 384 - 144)
                sheet.paste(make_tile(tinted, pivot, hoplite=col > 0),
                            (left + col * TILE[0], y + label_h))
    sheet_path = args.out / "archer_hoplite_red_blue_yellow_green_native.png"
    sheet.save(sheet_path)

    result = {
        "source": "locally extracted vanilla Archer walk phase 0 versus manifest-identical installed Hoplite walk phase 0",
        "installedManifestSha256": sha256(installed_manifest),
        "facingsMeasured": list(range(8)),
        "facingsShown": list(FACINGS),
        "teamMaskInstalled": CURRENT_MASK,
        "teamMaskProposal": 1.0,
        "shieldBeautyRgbProposal": PROPOSED_SHIELD_RGB,
        "shader": "mainRGB * ((1 - maskR) + maskR * paletteRGB)",
        "statistics": {},
    }
    for team_name, by_label in stats.items():
        result["statistics"][team_name] = {}
        for label, values in by_label.items():
            result["statistics"][team_name][label] = {
                "teamPixels": values["pixels"],
                "medianTeamLuma": round(float(np.median(values["luma"])), 2),
                "medianTeamChroma": round(float(np.median(values["chroma"])), 2),
            }
    metrics_path = args.out / "comparison_metrics.json"
    metrics_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(sheet_path)
    print(metrics_path)
    for team_name, by_label in result["statistics"].items():
        print(team_name, {label: item["medianTeamLuma"] for label, item in by_label.items()})


if __name__ == "__main__":
    main()
