"""Make the Map Editor button picture for each preview unit from its own preview frames (system Python + Pillow).

For every unit folder in <out>/units with a portrait slot below, crops a head-and-torso window round the
frame's pivot (the feet) from the built pages and writes <out>/units/<Unit>/button.png, 96 x 76 with a
transparent ground (the button shows it at 48 x 38). Our frames only. An earlier button.png is first moved
to <out>/old/<Unit>/button.bak.v<n>.png.

  py -3.13 runtime/preview/tools/make_button_icons.py
"""
import argparse
import csv
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
# unit: (sprite file, slot): a standing frame facing the camera (idle phase 1, front facing)
PORTRAITS = {
    "Hoplite": ("body_pikeman", 192),          # alert idle phase 1 (one facing, front)
    "Vanguard": ("body_skirmisher", 987),      # javelin-kit idle phase 1, facing 3
    "FireSiphoner": ("body_arab_grenadier", 640),   # alert idle phase 1 (one facing, front)
    "Sentinel": ("body_archer", 688),          # idle phase 1 (one facing, front)
}
SIZE = (96, 76)
WINDOW = (96, 76)        # frame pixels round the pivot: width, height (1:1, so the pixels stay crisp)
ABOVE_FEET = 106         # the window's top, frame pixels above the pivot (helmet tops are about 85-95)


def frame_image(folder, slot):
    rows = {(int(r["slot"]), int(r["alt"])): r for r in
            csv.DictReader(open(folder / "frames.tsv", encoding="utf-8"), delimiter="\t")}
    r = rows[(slot, 0)]
    page = Image.open(folder / f"page{r['page']}.png").convert("RGBA")
    x, y, w, h = int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"])
    top = page.height - (y + h)
    crop = page.crop((x, top, x + w, top + h))
    pivot = (float(r["pivot_x"]) * w, h - float(r["pivot_y"]) * h)       # from the top-left
    return crop, pivot


def set_aside(path, unit):
    if not path.exists():
        return
    old = HERE.parent / "out" / "old" / unit
    old.mkdir(parents=True, exist_ok=True)
    n = 1
    while (old / f"button.bak.v{n}.png").exists():
        n += 1
    path.rename(old / f"button.bak.v{n}.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default=str(HERE.parent / "out" / "units"))
    args = ap.parse_args()
    units = Path(args.units)
    for unit, (file_name, slot) in PORTRAITS.items():
        folder = units / unit / file_name
        if not (folder / "frames.tsv").exists():
            continue
        frame, (px, py) = frame_image(folder, slot)
        left, top = round(px - WINDOW[0] / 2), round(py - ABOVE_FEET)
        canvas = Image.new("RGBA", WINDOW, (0, 0, 0, 0))
        # the window may reach past the frame's edges on any side: place the overlap only
        canvas.alpha_composite(frame, dest=(max(-left, 0), max(-top, 0)), source=(max(left, 0), max(top, 0)))
        icon = canvas.resize(SIZE, Image.Resampling.LANCZOS)
        out = units / unit / "button.png"
        set_aside(out, unit)
        icon.save(out)
        print(f"{unit}: button.png from {file_name} slot {slot} ({frame.width}x{frame.height} frame)")


if __name__ == "__main__":
    main()
