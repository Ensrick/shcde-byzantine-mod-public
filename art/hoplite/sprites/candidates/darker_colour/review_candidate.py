"""Native-size Archer/current/darker red-blue comparison from saved frames.

The RGB multiplication reproduces the game's team-colour shader equation. This
is an offline approximation, so author review in the game is still required.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


PALETTE = {"red": (0.800, 0.109, 0.219), "blue": (0.058, 0.572, 0.831)}
LUMA = np.array((0.2126, 0.7152, 0.0722), dtype=np.float64)
TILE_SIZE = (154, 170)
GROUND = (77, 149)


def rgba(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


def shader(color: np.ndarray, mask: np.ndarray, team: tuple) -> np.ndarray:
    strength = mask[:, :, 0:1].astype(np.float64) / 255.0
    out = color.copy()
    out[:, :, :3] = np.rint(color[:, :, :3].astype(np.float64) *
                           ((1 - strength) + strength * np.asarray(team))).astype(np.uint8)
    return out


def metric(tinted: np.ndarray, mask: np.ndarray) -> tuple[float, int]:
    selection = (tinted[:, :, 3] >= 220) & (mask[:, :, 0] >= 128)
    luminance = tinted[:, :, :3].astype(np.float64) @ LUMA
    return luminance[selection], int(selection.sum())


def tile(sprite: np.ndarray, pivot: tuple[float, float], hoplite: bool) -> Image.Image:
    image = Image.fromarray(sprite, "RGBA")
    if hoplite:
        image = image.resize((round(image.width * 0.9), round(image.height * 0.9)), Image.Resampling.NEAREST)
        pivot = (pivot[0] * 0.9, pivot[1] * 0.9)
    dx, dy = round(GROUND[0] - pivot[0]), round(GROUND[1] - pivot[1])
    canvas = Image.new("RGBA", TILE_SIZE, (103, 95, 83, 255))
    left, top = max(0, -dx), max(0, -dy)
    right, bottom = min(image.width, TILE_SIZE[0] - dx), min(image.height, TILE_SIZE[1] - dy)
    if right > left and bottom > top:
        canvas.alpha_composite(image.crop((left, top, right, bottom)), (dx + left, dy + top))
    return canvas.convert("RGB")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archer", type=Path, required=True)
    parser.add_argument("--current", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--group", default="walk")
    parser.add_argument("--phase", default="walk_p00", help="frame prefix before _f0.._f7")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((args.archer.parent / "native-military-metadata.json").read_text(encoding="utf-8"))
    archer = {row["facing"]: row for row in meta["sprites"] if row["group"] == "body_archer"}
    if set(archer) != set(range(8)):
        raise ValueError("vanilla Archer extraction lacks eight facings")
    columns = ("Vanilla Archer", "Current Hoplite", "Darker candidate")
    facings_shown = (3, 5)
    margin, header, row_height = 82, 53, 198
    sheet = Image.new("RGB", (margin + 3 * TILE_SIZE[0], header + 4 * row_height), (42, 40, 38))
    draw = ImageDraw.Draw(sheet)
    draw.text((8, 5), "Native-size red/blue comparison: Archer | installed Hoplite | darker candidate", fill="white")
    draw.text((8, 20), "1 output pixel = 1 game pixel; same team palette and ground pivot", fill="white")
    for x, label in enumerate(columns):
        draw.text((margin + x * TILE_SIZE[0] + 3, 40), label, fill="white")
    readings = {team: {name: [] for name in columns} for team in PALETTE}
    counts = {team: {name: 0 for name in columns} for team in PALETTE}
    for facing in range(8):
        ac = rgba(args.archer / f"body_archer-{facing}.png")
        am = rgba(args.archer / f"body_archer-{facing}_m.png")
        hc = rgba(args.current / "frames" / args.group / f"{args.phase}_f{facing}.png")
        hm = rgba(args.current / "frames" / args.group / f"{args.phase}_f{facing}_m.png")
        dc = rgba(args.candidate / "frames" / args.group / f"{args.phase}_f{facing}.png")
        dm = rgba(args.candidate / "frames" / args.group / f"{args.phase}_f{facing}_m.png")
        if ac.shape != am.shape or hc.shape != hm.shape or not np.array_equal(hm, dm):
            raise ValueError(f"facing {facing}: mask or frame mismatch")
        for team_name, rgb in PALETTE.items():
            versions = ((ac, am), (hc, hm), (dc, dm))
            for column, (color, mask) in enumerate(versions):
                tinted = shader(color, mask, rgb)
                luminance, count = metric(tinted, mask)
                readings[team_name][columns[column]].extend(luminance.tolist())
                counts[team_name][columns[column]] += count
                if facing not in facings_shown:
                    continue
                row = 2 * list(PALETTE).index(team_name) + facings_shown.index(facing)
                y = header + row * row_height
                if column == 0:
                    rec = archer[facing]
                    pivot = (rec["pivot"]["x"] * tinted.shape[1],
                             (1 - rec["pivot"]["y"]) * tinted.shape[0])
                else:
                    pivot = (192, 240)
                sheet.paste(tile(tinted, pivot, column > 0),
                            (margin + column * TILE_SIZE[0], y + 18))
                if column == 0:
                    draw.text((5, y + 6), f"{team_name} f{facing}", fill="white")
    image_path = args.out / f"archer_current_darker_{args.group}_red_blue_native.png"
    sheet.save(image_path)
    summary = {
        "schema": "hoplite_darker_archer_review/1",
        "method": "Unlit/TeamColour RGB equation, source mask R, eight walk facings",
        "palette": PALETTE,
        "facingsMeasured": list(range(8)),
        "facingsShown": list(facings_shown),
        "spriteScale": 0.9,
        "group": args.group,
        "phase": args.phase,
        "metrics": {team: {name: {
            "medianTeamLuma": round(float(np.median(readings[team][name])), 2),
            "teamPixels": counts[team][name],
        } for name in columns} for team in PALETTE},
    }
    metric_path = args.out / "comparison_metrics.json"
    metric_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(image_path)
    print(metric_path)
    for team, values in summary["metrics"].items():
        print(team, {name: entry["medianTeamLuma"] for name, entry in values.items()})


if __name__ == "__main__":
    main()
