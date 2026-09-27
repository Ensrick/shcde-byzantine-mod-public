"""Build the Byzantine Map Editor tab and ten unframed buttons from real idle frames.

Run: py -3 runtime/units/tools/build_editor_menu_art.py
The mounted Border Rider uses both atlas layers aligned by their saved pivots.
"""

import csv
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

REPO = Path(__file__).resolve().parents[3]
ART = REPO / "runtime/preview/out"
OUT = REPO / "runtime/units/assets"


@dataclass(frozen=True)
class Idle:
    key: str
    slot: int
    layers: tuple[str, ...]


# Front facing is 3 on eight-facing carriers. Pikeman's idle is front-only.
# These are the atlas folders preferred by runtime/units/install.ps1.
IDLES = (
    Idle("hoplite", 192, ("units/Hoplite/body_pikeman",)),
    Idle("sentinel", 688, ("identity_units/Sentinel/body_archer",)),
    Idle("vanguard", 987, ("identity_units/Vanguard/body_skirmisher",)),
    Idle("border_rider", 1202, ("units/BorderRider/body_horse_archer",
                                "units/BorderRider/body_horse_archer_top")),
    Idle("cataphract", 386, ("identity_units/Cataphract/body_knight",)),
    Idle("varangian_danish_axe", 131, ("identity_units/Varangian/danish_axe/body_swordsman",)),
    Idle("varangian_sword_shield", 131, ("identity_units/Varangian/sword_shield/body_swordsman",)),
    Idle("varangian_one_hand_axe", 131, ("identity_units/Varangian/one_hand_axe/body_swordsman",)),
    Idle("icon_bearer", 643, ("identity_units/IconBearer/body_bedouin_healer",)),
    Idle("fire_siphoner", 643, ("units/FireSiphoner/body_arab_grenadier",)),
)


def atlas_frame(folder: str, slot: int) -> tuple[Image.Image, tuple[float, float]]:
    atlas = ART / folder
    with (atlas / "frames.tsv").open(newline="", encoding="utf-8") as stream:
        rows = [r for r in csv.DictReader(stream, delimiter="\t")
                if int(r["slot"]) == slot and int(r["alt"]) == 0]
    if len(rows) != 1:
        raise ValueError(f"{folder}: expected one primary idle slot {slot}, got {len(rows)}")
    r = rows[0]
    with Image.open(atlas / f"page{int(r['page'])}.png") as page:
        x, y, w, h = (int(r[k]) for k in ("x", "y", "w", "h"))
        top = page.height - y - h  # Atlas TSV lower-left to Pillow upper-left.
        if min(x, top, w, h) < 0 or x + w > page.width or top + h > page.height:
            raise ValueError(f"{folder}: idle slot {slot} leaves atlas page")
        sprite = page.crop((x, top, x + w, top + h)).convert("RGBA")
    if sprite.getchannel("A").getbbox() is None:
        raise ValueError(f"{folder}: idle slot {slot} is empty")
    return sprite, (float(r["pivot_x"]) * w, (1 - float(r["pivot_y"])) * h)


def compose_idle(spec: Idle) -> Image.Image:
    layers = [atlas_frame(folder, spec.slot) for folder in spec.layers]
    left = min(-pivot[0] for _, pivot in layers)
    top = min(-pivot[1] for _, pivot in layers)
    right = max(im.width - pivot[0] for im, pivot in layers)
    bottom = max(im.height - pivot[1] for im, pivot in layers)
    composed = Image.new("RGBA", (int(right - left + 1), int(bottom - top + 1)))
    for im, pivot in layers:
        composed.alpha_composite(im, (round(-pivot[0] - left), round(-pivot[1] - top)))
    box = composed.getchannel("A").getbbox()
    return composed.crop(box) if box else composed


def unit_button(spec: Idle) -> None:
    portrait = compose_idle(spec)
    # Keep the complete idle silhouette. The transparent one-pixel perimeter avoids
    # a visible frame around any unit, including all three Varangian loadouts.
    portrait.thumbnail((42, 52), Image.Resampling.LANCZOS)
    button = Image.new("RGBA", (44, 55))
    button.alpha_composite(portrait, ((44 - portrait.width) // 2, 54 - portrait.height))
    alpha = button.getchannel("A")
    if alpha.getbbox() is None or any((alpha.crop((0, 0, 44, 1)).getbbox(),
                                      alpha.crop((0, 54, 44, 55)).getbbox(),
                                      alpha.crop((0, 0, 1, 55)).getbbox(),
                                      alpha.crop((43, 0, 44, 55)).getbbox())):
        raise ValueError(f"{spec.key}: expected a full-body icon with a transparent perimeter")
    button.save(OUT / f"menu_{spec.key}.png")


def spear_shield() -> Image.Image:
    """Bronze shield and leaf spearhead at the native 60x70 resource size."""
    s = 4
    im = Image.new("RGBA", (60 * s, 70 * s))
    d = ImageDraw.Draw(im)
    def rect(v):
        return tuple(n * s for n in v)
    d.rounded_rectangle(rect((2, 2, 57, 67)), radius=5*s,
                        fill=(42, 36, 29, 255), outline=(153, 125, 75, 255), width=4*s)
    outline = [(14, 10), (46, 10), (50, 16), (48, 42), (43, 51), (30, 62),
               (17, 51), (12, 42), (10, 16)]
    inner = [(17, 14), (43, 14), (46, 19), (44, 40), (40, 48), (30, 57),
             (20, 48), (16, 40), (14, 19)]
    d.polygon([(x*s, y*s) for x, y in outline], fill=(156, 126, 72, 255),
              outline=(220, 188, 110, 255))
    d.polygon([(x*s, y*s) for x, y in inner], fill=(82, 62, 43, 255),
              outline=(38, 31, 26, 255))
    d.rectangle(rect((28, 26, 32, 49)), fill=(139, 100, 59, 255))
    d.line(rect((28, 26, 28, 49)), fill=(203, 150, 77, 255), width=s)
    d.polygon([(30*s, 12*s), (37*s, 24*s), (32*s, 32*s),
               (28*s, 32*s), (23*s, 24*s)], fill=(168, 173, 163, 255),
              outline=(45, 46, 43, 255))
    d.line([(30*s, 14*s), (30*s, 31*s)], fill=(226, 225, 207, 255), width=s)
    return im.resize((60, 70), Image.Resampling.LANCZOS)


def tab_art() -> None:
    normal = spear_shield()
    for name, brightness in (("normal", 1.0), ("hover", 1.12),
                             ("active", 1.2), ("disabled", 0.48)):
        ImageEnhance.Brightness(normal).enhance(brightness).save(OUT / f"tab_{name}.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for spec in IDLES:
        unit_button(spec)
    tab_art()
    print(f"Wrote {len(IDLES)} real idle icons and 4 spear-shield tab states to {OUT}")


if __name__ == "__main__":
    main()
