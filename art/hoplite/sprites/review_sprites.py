"""Review images for the Hoplite sprites (system Python + Pillow). No game art is read or shown.

  py -3 review_sprites.py lighting    lighting test sheet: presets x (idle, walk, thrust) x 8 facings, team
                                      colour previews, and the rim-shading light estimate of our own frames
  py -3 review_sprites.py blocks      per block: 8-facing sheet at native size and at 3x nearest neighbour,
                                      and a GIF at the carrier's timing; plus the formation image

Frames are shown the way the game's Unlit/TeamColour shader draws them (VANILLA_STYLE_FINDINGS.md:31-35):
rgb x ((1 - R) + R x player colour), over a plain earth ground. Player colours are approximations.
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import carrier  # noqa: E402

FRAMES = HERE / "out" / "frames"
REVIEW = HERE / "review"
OUT_REVIEW = HERE / "out" / "review"
EARTH = (122, 104, 74)
SHEET_BG = (30, 30, 32)
INK = (225, 225, 225)
DIM = (160, 160, 160)
PLAYER = {"red": (230, 45, 35), "blue": (45, 85, 220), "yellow": (235, 200, 40), "green": (60, 170, 60)}


def font(size, bold=False):
    for name in (("arialbd.ttf" if bold else "arial.ttf"), "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


F_TITLE, F_TEXT, F_SMALL = font(22, True), font(15), font(12)


def tinted(frame_png, mask_png, colour):
    """The game's draw: rgb x ((1 - R) + R x team), straight alpha kept. colour None = the raw sprite."""
    im = Image.open(frame_png).convert("RGBA")
    if colour is None:
        return im
    rgb = np.asarray(im).astype(np.float64)
    r = np.asarray(Image.open(mask_png).convert("RGBA"))[:, :, 0].astype(np.float64)[:, :, None] / 255.0
    team = np.array(colour, dtype=np.float64) / 255.0
    out = rgb.copy()
    out[:, :, :3] = rgb[:, :, :3] * ((1.0 - r) + r * team)
    return Image.fromarray(np.rint(np.clip(out, 0, 255)).astype(np.uint8))


def load_group(group):
    man = json.loads((FRAMES / group / "frames.json").read_text(encoding="utf-8"))
    return man, {f["key"]: f for f in man["frames"]}


def union_box(recs):
    b = [min(r["finished_bounds"][0] for r in recs), min(r["finished_bounds"][1] for r in recs),
         max(r["finished_bounds"][2] for r in recs), max(r["finished_bounds"][3] for r in recs)]
    return [b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2]


def cell(group, rec, box, colour, scale, bg=EARTH, pivot_mark=False):
    im = tinted(FRAMES / group / rec["image"], FRAMES / group / rec["mask"], colour).crop(box)
    base = Image.new("RGBA", im.size, bg + (255,))
    base.alpha_composite(im)
    if pivot_mark:
        man_px, man_py = rec["_pivot"]
        x, y = man_px - box[0], man_py - box[1]
        d = ImageDraw.Draw(base)
        d.point([(x, y)], fill=(0, 255, 255, 255))
    if scale != 1:
        base = base.resize((base.width * scale, base.height * scale), Image.Resampling.NEAREST)
    return base


class Sheet:
    """Top-to-bottom sheet builder: text lines and rows of labelled image cells."""

    def __init__(self, width):
        self.width, self.items, self.y = width, [], 16

    def text(self, s, f=F_TEXT, fill=INK, gap=4):
        self.items.append(("text", (16, self.y), s, f, fill))
        self.y += f.size + gap

    def row(self, label, cells, labels=None, gap=8, label_w=150, max_width=None):
        """Cells left to right after the label; with max_width the row wraps onto further lines."""
        self.items.append(("text", (16, self.y + 2), label, F_SMALL, DIM))
        lab_h = 18 if labels else 0
        x0 = 16 + label_w
        x, line_h = x0, (label.count("\n") + 1) * 14
        for i, c in enumerate(cells):
            if max_width and x > x0 and x + c.width > max_width:
                self.y += line_h + lab_h + 6
                x, line_h = x0, 0
            self.items.append(("img", (x, self.y), c))
            if labels:
                self.items.append(("text", (x, self.y + c.height + 2), labels[i], F_SMALL, DIM))
            x += c.width + gap
            line_h = max(line_h, c.height)
            self.width = max(self.width, x + 16)
        self.y += line_h + lab_h + 10

    def save(self, path):
        img = Image.new("RGB", (self.width, self.y + 16), SHEET_BG)
        d = ImageDraw.Draw(img)
        for it in self.items:
            if it[0] == "text":
                d.text(it[1], it[2], font=it[3], fill=it[4])
            else:
                img.paste(it[2].convert("RGB"), it[1])
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path, optimize=True)
        print("wrote", path, img.size, f"{path.stat().st_size / 1e6:.2f} MB")
        return img


# --------------------------------------------------------------------------- light estimate
# measure-native-light.py estimate() (Expansion, ART-15), unchanged, applied to OUR frames only.

def estimate_light(path, exclude=None):
    """exclude: boolean image of pixels kept out of the FIT (ours: the shield and spear, which natives lack),
    dilated by 2 px. The outline normals still come from the whole silhouette, as in the original: cutting
    the props out of the silhouette would invent edges wherever they cross the body."""
    im = np.asarray(Image.open(path).convert("RGBA")).astype(float)
    a = im[..., 3]
    rgb = im[..., :3]
    body = (a >= 250) & (rgb.max(2) > 8)
    keep_out = None
    if exclude is not None:
        grown = Image.fromarray((exclude * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
        keep_out = np.asarray(grown) > 0
    alpha_img = Image.fromarray((body * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
    s = np.asarray(alpha_img).astype(float) / 255
    gy, gx = np.gradient(s)
    mag = np.hypot(gx, gy)
    nx, ny = -gx / np.maximum(mag, 1e-9), gy / np.maximum(mag, 1e-9)
    lum = rgb @ np.array([.2126, .7152, .0722])
    mx, mn = rgb.max(2), rgb.min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    grey = body & (sat < 0.22) & (lum >= 35)
    if keep_out is not None:
        grey &= ~keep_out
    rim = grey & (s > 0.25) & (s < 0.9) & (mag > 0.05)
    interior = grey & (s >= 0.999)
    if rim.sum() < 40:
        return None
    X = np.stack([np.ones(rim.sum()), nx[rim], ny[rim]], 1)
    y = lum[rim]
    keep = np.ones(len(y), bool)
    for _ in range(2):
        coef, *_ = np.linalg.lstsq(X[keep], y[keep], rcond=None)
        res = y - X @ coef
        keep = np.abs(res) < 2.5 * res[keep].std()
    amb, kx, ky = coef
    return dict(rimPixels=int(keep.sum()), azimuthDeg=round(math.degrees(math.atan2(ky, kx)) % 360, 1),
                rimModulation=round(float(math.hypot(kx, ky)), 2),
                interiorMean=round(float(lum[interior].mean()), 2) if interior.any() else None)


def circ_mean(deg, w):
    r = np.radians(deg)
    c, s = np.sum(w * np.cos(r)), np.sum(w * np.sin(r))
    return round(math.degrees(math.atan2(s, c)) % 360, 1), round(float(math.hypot(c, s) / np.sum(w)), 3)


def body_luminance(path):
    im = np.asarray(Image.open(path).convert("RGBA")).astype(float)
    body = im[..., 3] >= 250
    return float((im[..., :3][body] @ np.array([.2126, .7152, .0722])).mean())


# --------------------------------------------------------------------------- lighting test

def lighting():
    cfg = json.loads((HERE / "sprite_config.json").read_text(encoding="utf-8"))
    presets = cfg["lighting_test"]["presets"]
    sheet = Sheet(1200)
    shaft_scale = json.loads((FRAMES / f"lighting/{presets[0]}" / "frames.json").read_text(encoding="utf-8")) \
        .get("readability", {}).get("shaft_scale", 1.0)
    sheet.text(f"Hoplite sprites: lighting test, {', '.join(presets)} (the team lead's pick, 2026-09-25), shafts "
               f"x{shaft_scale:.1f}; still provisional until the author sees it in game", F_TITLE, gap=8)
    measures = {}
    for preset in presets:
        man, recs = load_group(f"lighting/{preset}")
        walk = [recs[f"walk_p00_f{f}"] for f in range(8)]
        res = {}
        for mode in ("all", "body_only"):
            est = {}
            for f, r in enumerate(walk):
                excl = None
                if mode == "body_only":
                    raw = np.asarray(Image.open(HERE / "out" / "raw" / f"lighting/{preset}" / r["raw_mask"]).convert("RGBA"))
                    excl = (raw[..., 1] >= 64) | (raw[..., 2] >= 64)
                est[f] = estimate_light(FRAMES / f"lighting/{preset}" / r["image"], excl)
            az = np.array([e["azimuthDeg"] for e in est.values() if e])
            w = np.array([e["rimModulation"] for e in est.values() if e])
            m, R = circ_mean(az, w)
            ratio = round(float(np.mean([e["rimModulation"] / e["interiorMean"] for e in est.values()
                                         if e and e["interiorMean"]])), 3)
            res[mode] = {"per_facing": est, "mean_azimuth_deg": m, "resultant": R, "rim_over_interior": ratio}
        lum = round(float(np.mean([body_luminance(FRAMES / f"lighting/{preset}" / r["image"]) for r in walk])), 1)
        li = man["lighting"]
        key = np.array(li["key"]["location_m"]) - np.array(cfg["lighting"]["target_m"])
        e = math.radians(30.0)
        key_az = round(math.degrees(math.atan2(key[1] * math.sin(e) + key[2] * math.cos(e), key[0])) % 360, 1)
        measures[preset] = {"estimate_all_pixels": res["all"], "estimate_body_only": res["body_only"],
                            "walk_body_luminance_mean": lum, "key_screen_azimuth_deg": key_az, "lights": li}
    for preset in presets:
        man, recs = load_group(f"lighting/{preset}")
        me, li = measures[preset], man["lighting"]
        a, b = me["estimate_all_pixels"], me["estimate_body_only"]
        sheet.text(f"{preset}:  key at {li['key']['location_m']} m, {li['key']['energy_w']:.0f} W, disk "
                   f"{li['key']['size_m']:.1f} m (screen azimuth {me['key_screen_azimuth_deg']} deg);  fill at "
                   f"{li['fill']['location_m']} m, {li['fill']['energy_w']:.0f} W, disk {li['fill']['size_m']:.1f} m"
                   f"{' (aimed)' if li['fill']['aimed_at_target'] else ' (inherited rotation)'};  world "
                   f"{li['world']['strength']}", F_TEXT, gap=2)
        sheet.text(f"    Rim-shading light estimate (LIGHTING.md method) on our walk phase 0, 8 facings: body only "
                   f"(shield and spear left out) {b['mean_azimuth_deg']} deg (R {b['resultant']}), rim/interior "
                   f"{b['rim_over_interior']};  all pixels {a['mean_azimuth_deg']} deg (R {a['resultant']}).  Body "
                   f"luminance {me['walk_body_luminance_mean']}.", F_SMALL, fill=DIM, gap=2)
        sheet.text("    Native numbers (LIGHTING.md, no native pixels used): mean 135.4 deg, Pikeman 137.6 deg, "
                   "rim/interior 0.138; installed Ranger 92.9 deg, 0.286.", F_SMALL, fill=DIM, gap=8)
        for block, title, scale in (("idle", "guard (idle 1)", 3), ("walk", "walk 0", 3),
                                    ("melee_level", "thrust (melee 4)", 2)):
            phase = {"idle": 1, "walk": 0, "melee_level": 4}[block]
            rows = [recs[f"{block}_p{phase:02d}_f{f}"] for f in range(8)]
            box = union_box(rows)
            cells = [cell(f"lighting/{preset}", r, box, PLAYER["red"], scale) for r in rows]
            sheet.row(f"{preset}\n{title}\n{scale}x, red player", cells,
                      [f"facing {f} {carrier.FACING_NAMES[f]}" for f in range(8)])
        native = []
        for block, phase in (("idle", 1), ("walk", 0), ("melee_level", 4)):
            rows = [recs[f"{block}_p{phase:02d}_f{f}"] for f in range(8)]
            box = union_box(rows)
            native += [cell(f"lighting/{preset}", r, box, PLAYER["red"], 1) for r in rows]
        sheet.row(f"{preset}\nnative size (1x)", native, gap=4)
    man, recs = load_group(f"lighting/{presets[0]}")
    for f in (3, 5):
        r = recs[f"idle_p01_f{f}"]
        box = union_box([r])
        cells = [cell(f"lighting/{presets[0]}", r, box, None, 3)]
        cells += [cell(f"lighting/{presets[0]}", r, box, PLAYER[c], 3) for c in PLAYER]
        sheet.row(f"team colour\n{presets[0]}, facing {f}\nprovisional region:\nshield face",
                  cells, ["raw sprite (neutral)"] + [f"{c} player (approx.)" for c in PLAYER])
    sheet.text("Team colour region is PROVISIONAL (the author's open decision): the shield's painted face, rendered "
               "neutral grey so the game's multiply shows the player colour.", F_SMALL, fill=DIM)
    sheet.text("Shadow: posed mesh (spear excluded) sheared (x + 0.035z, y - 0.09z), black, alpha 149/255. No outline. "
               "Cycles CPU 64 samples, no denoise, 0.75 px filter, Standard, Look None. 57.37 px/m, 30 deg ortho.",
               F_SMALL, fill=DIM)
    calib = measure_groups(sorted(f"lighting/{p.name}" for p in (FRAMES / "lighting").iterdir()
                                  if (p / "frames.json").exists()))
    for g, v in calib.items():
        li = json.loads((FRAMES / g / "frames.json").read_text(encoding="utf-8"))["lighting"]
        v["key"] = {k: li["key"][k] for k in ("location_m", "energy_w")}
        v["fill"] = {k: li["fill"][k] for k in ("location_m", "energy_w")}
        v["world"] = li["world"]["strength"]
    sheet.text("Calibration (body-only estimate, walk phase 0, 8 facings; native mean 135.4 deg, rim/interior 0.138):",
               F_SMALL, fill=INK, gap=2)
    for g, v in calib.items():
        sheet.text(f"    {g.split('/')[1]:12s} {v['azimuth_deg']:6.1f} deg  R {v['resultant']:.2f}  rim/interior "
                   f"{v['rim_over_interior']:.3f}  body luminance {v['body_luminance']:6.1f}   key {v['key']['location_m']} m "
                   f"{v['key']['energy_w']:.0f} W, front fill {v['fill']['energy_w']:.0f} W, world {v['world']}",
                   F_SMALL, fill=DIM, gap=1)
    sheet.save(REVIEW / "lighting_test.png")
    OUT_REVIEW.mkdir(parents=True, exist_ok=True)
    (HERE / "review" / "lighting_measure.json").write_text(json.dumps({"presets": measures, "calibration": calib},
                                                                      indent=1), encoding="utf-8")
    for p, me in measures.items():
        print(p, "key", me["key_screen_azimuth_deg"], "body-only",
              {k: me["estimate_body_only"][k] for k in ("mean_azimuth_deg", "resultant", "rim_over_interior")},
              "all", {k: me["estimate_all_pixels"][k] for k in ("mean_azimuth_deg", "resultant")},
              "lum", me["walk_body_luminance_mean"])


# --------------------------------------------------------------------------- blocks

BLOCK_TITLES = {
    "walk": "walk, 16 phases (slots 0-127)", "walk_x": "walk x alternates, halfway frames (slots 0x-127x)",
    "idle": "idle, 30 phases, front only (slots 192-221)", "melee_up": "melee, up pitch (slots 290-353)",
    "melee_level": "melee, level (slots 354-417; also the attack on buildings)",
    "melee_down": "melee, down pitch (slots 418-481)", "celebrate": "celebrate (slots 128-191)",
    "sit": "sit and rest, front only (slots 222-253)", "dig": "dig moat (slots 482-601)",
    "death_back": "death, backward fall (slots 602-793)", "death_back_arrow": "death, backward fall with arrow (794-985)",
    "death_forward": "death, forward fall (slots 986-1177)",
}
COMMIT_LIMIT = 3.0e6


def facing_boxes(recs):
    out = {}
    for r in recs:
        out.setdefault(r["facing"], []).append(r)
    return {f: union_box(rs) for f, rs in out.items()}


def save_limited(img_path, sheet):
    """Committed review/ if under ~3 MB, else out/review/ (git-ignored)."""
    img = sheet.save(img_path)
    if img_path.stat().st_size > COMMIT_LIMIT:
        alt = OUT_REVIEW / img_path.name
        alt.parent.mkdir(parents=True, exist_ok=True)
        img_path.replace(alt)
        print("  over the commit limit, moved to", alt)
        return alt
    return img_path


def block_sheet(block, scale, facings=None, suffix=""):
    """Native-size sheets are committed (review/); 3x sheets stay local (out/review/)."""
    man, recs = load_group(block)
    rs = list(recs.values())
    boxes = facing_boxes(rs)
    phases = sorted({r["phase"] for r in rs})
    sheet = Sheet(800)
    sheet.text(f"Hoplite sprites: {BLOCK_TITLES.get(block, block)}  ({scale}x{' nearest neighbour' if scale > 1 else ', native size'})",
               F_TITLE, gap=6)
    src = rs[0]["source"]
    sheet.text(f"Source {src['source']} action {src['action']}; 57.37 px/m, pivot = projected ground origin; each row "
               f"is registered on the pivot. Shown with a red player colour (approx.) over plain earth.", F_SMALL, fill=DIM,
               gap=8)
    for f in [f for f in (facings or sorted(boxes)) if f in boxes]:
        row = [recs[f"{block}_p{p:02d}_f{f}"] for p in phases if f"{block}_p{p:02d}_f{f}" in recs]
        cells = [cell(block, r, boxes[f], PLAYER["red"], scale) for r in row]
        sheet.row(f"facing {f}\n{carrier.FACING_NAMES[f]}", cells, [f"{'x' if block == 'walk_x' else ''}{r['phase']}"
                                                                    for r in row], gap=4 * scale, label_w=110,
                  max_width=3200 if scale == 1 else 6400)
    return save_limited((REVIEW if scale == 1 else OUT_REVIEW) / f"{block}_sheet_{scale}x{suffix}.png", sheet)


def sheet_needs_split(block, scale, limit=6400):
    """True when a scale-x sheet of all 8 facings would wrap its rows (wide poses: melee, dig, deaths)."""
    _man, recs = load_group(block)
    boxes = facing_boxes(list(recs.values()))
    phases = len({r["phase"] for r in recs.values()})
    return max((b[2] - b[0]) * scale + 4 * scale for b in boxes.values()) * phases + 150 > limit


def gif_durations(updates):
    """Carrier updates (25 ms each) -> GIF delays in 10 ms units, error diffused so the total is exact."""
    out, t, shown = [], 0.0, 0
    for u in updates:
        t += u * 25.0
        cs = int(round(t / 10.0)) - shown
        cs = max(cs, 2)
        out.append(cs * 10)
        shown += cs
    return out


def gif_layout(cells, cols):
    """Facing cells in a grid of `cols` columns on the sheet background."""
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    w = max(sum(c.width for c in r) + 6 * (len(r) + 1) for r in rows)
    hs = [max(c.height for c in r) for r in rows]
    img = Image.new("RGB", (w, sum(hs) + 6 * (len(rows) + 1)), SHEET_BG)
    y = 6
    for r, h in zip(rows, hs):
        x = 6
        for c in r:
            img.paste(c.convert("RGB"), (x, y))
            x += c.width + 6
        y += h + 6
    return img


def block_gif(block, scale=2, max_width=2600):
    """All facings at the carrier's timing (40 updates/s): one row of 8, or a 4 x 2 grid for wide poses,
    at `scale` (2), or native size when even the grid would be wider than max_width."""
    if block == "walk":
        steps = carrier.timeline_walk_with_x()
        mans = {b: load_group(b)[1] for b in ("walk", "walk_x") if (FRAMES / b / "frames.json").exists()}
        if "walk_x" not in mans:
            steps = [("walk", p, 3) for p, _u in carrier.timeline("walk")]
    else:
        steps = [(block, p, u) for p, u in carrier.timeline(block)]
        mans = {block: load_group(block)[1]}
    allrecs = [r for recs in mans.values() for r in recs.values()]
    boxes = facing_boxes(allrecs)
    facings = sorted(boxes)
    widths = [boxes[f][2] - boxes[f][0] for f in facings]
    cols = len(facings)
    if cols == 8 and sum(widths) * scale + 6 * (cols + 1) > max_width:
        cols = 4
        if max(sum(widths[:4]), sum(widths[4:])) * scale + 30 > max_width:
            scale = 1
    cache, frames = {}, []
    for b, p, _u in steps:
        k = (b, p)
        if k not in cache:
            cells = [cell(b, mans[b][f"{b}_p{p:02d}_f{f}"], boxes[f], PLAYER["red"], scale) for f in facings]
            cache[k] = gif_layout(cells, cols)
        frames.append(cache[k])
    durations = gif_durations([u for _b, _p, u in steps])
    OUT_REVIEW.mkdir(parents=True, exist_ok=True)
    path = OUT_REVIEW / f"{block}_carrier_timing.gif"             # local only (out/ is git-ignored)
    pal = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=255) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=durations, loop=0, disposal=1, optimize=False)
    total = sum(u for _b, _p, u in steps)
    print("wrote", path, f"{len(frames)} frames, {total} updates = {total / 40:.2f} s at 40 updates/s, "
          f"{scale}x, {cols} per row, {path.stat().st_size / 1e6:.2f} MB")


def ground_image(W, H, seed=3):
    ground = Image.new("RGBA", (W, H), EARTH + (255,))
    g = np.asarray(ground).astype(np.float64)
    g[:, :, :3] = np.clip(g[:, :, :3] + np.random.default_rng(seed).normal(0, 3.0, (H, W, 1)), 0, 255)
    return Image.fromarray(g.astype(np.uint8))


def place(ground, block, phase, facing, player, x, y):
    """Composite one frame so its pivot (the ground point) lands on (x, y)."""
    man, recs = load_group(block)
    r = recs[f"{block}_p{phase:02d}_f{facing}"]
    im = tinted(FRAMES / block / r["image"], FRAMES / block / r["mask"], PLAYER[player])
    px, py_top = man["camera"]["pivot_px_top_left"]
    W, H = ground.size
    dx, dy = x - px, y - py_top
    sx, sy = max(0, -dx), max(0, -dy)
    src = im.crop((sx, sy, min(im.width, W - dx), min(im.height, H - dy)))
    ground.alpha_composite(src, (dx + sx, dy + sy))


# (block, phase, facing, player, pivot x, pivot y) on an 840 x 560 ground; drawn far (higher) to near
FORMATION = [
    ("idle", 1, 3, "red", 80, 196), ("idle", 11, 3, "red", 118, 204), ("idle", 22, 3, "red", 156, 212),
    ("celebrate", 7, 3, "red", 250, 184), ("celebrate", 3, 2, "red", 316, 200),
    ("sit", 20, 3, "red", 404, 182), ("sit", 26, 3, "red", 480, 196),
    ("dig", 9, 2, "red", 600, 172), ("dig", 14, 4, "red", 690, 190),
    ("walk", 3, 2, "red", 80, 330), ("walk", 11, 1, "red", 160, 354),
    ("melee_up", 4, 1, "red", 280, 330), ("melee_level", 4, 1, "red", 380, 350), ("melee_level", 7, 5, "blue", 470, 350),
    ("melee_down", 4, 5, "blue", 575, 330), ("walk", 6, 6, "blue", 780, 318),
    ("death_back_arrow", 24, 5, "red", 230, 470), ("death_back", 24, 1, "blue", 480, 462),
    ("death_forward", 24, 3, "blue", 720, 492),
]


def formation():
    """Hoplites in every state at native size on plain earth, two teams, like a game view."""
    have = {b for b in carrier.BLOCKS if (FRAMES / b / "frames.json").exists()}
    plan = [p for p in FORMATION if p[0] in have]
    W, H = 840, 560
    ground = ground_image(W, H)
    for spec in sorted(plan, key=lambda t: t[5]):
        place(ground, *spec)
    REVIEW.mkdir(parents=True, exist_ok=True)
    ground.convert("RGB").save(REVIEW / "formation_native.png", optimize=True)
    ground.convert("RGB").resize((W * 3, H * 3), Image.Resampling.NEAREST).save(REVIEW / "formation_3x.png", optimize=True)
    missing = sorted({p[0] for p in FORMATION} - have)
    print("wrote formation", len(plan), "units;", ("missing states: " + ", ".join(missing)) if missing else "all states")


OVERVIEW_FACING = 2           # a three-quarter view for the 8-facing states; idle and sit exist only at 3


def overview():
    """Every state's full phase sequence in one facing, native size, each row registered on the pivot."""
    sheet = Sheet(1200)
    sheet.text("Hoplite sprites: all states at native size (red player colour, plain earth)", F_TITLE, gap=4)
    sheet.text(f"One row per carrier block, every phase in order; 8-facing states at facing {OVERVIEW_FACING} "
               f"({carrier.FACING_NAMES[OVERVIEW_FACING]}), idle and sit at their only facing, 3 (front). Each row "
               "shares one box, so the pivot stays put.", F_SMALL, fill=DIM, gap=8)
    for block in carrier.BLOCKS:
        if not (FRAMES / block / "frames.json").exists():
            sheet.text(f"{block}: not rendered", F_SMALL, fill=(230, 120, 90), gap=6)
            continue
        man, recs = load_group(block)
        f = OVERVIEW_FACING if OVERVIEW_FACING in carrier.BLOCKS[block]["facings"] else carrier.FRONT
        row = sorted((r for r in recs.values() if r["facing"] == f), key=lambda r: r["phase"])
        box = union_box(row)
        b = carrier.BLOCKS[block]
        sheet.row(f"{block}\nslots {b['first']}-{b['last']}{'x' if b['alt'] else ''}\nfacing {f}",
                  [cell(block, r, box, PLAYER["red"], 1) for r in row],
                  [f"{'x' if b['alt'] else ''}{r['phase']}" for r in row], gap=3, label_w=130, max_width=2600)
    return save_limited(REVIEW / "all_states_overview.png", sheet)


def blocks():
    have = [b for b in carrier.BLOCKS if (FRAMES / b / "frames.json").exists()]
    for b in have:
        block_sheet(b, 1)
        if len(carrier.BLOCKS[b]["facings"]) == 8 and sheet_needs_split(b, 3):
            block_sheet(b, 3, facings=[0, 1, 2, 3], suffix="_f0-3")
            block_sheet(b, 3, facings=[4, 5, 6, 7], suffix="_f4-7")
        else:
            block_sheet(b, 3)
        if b != "walk_x":
            block_gif(b)
    formation()
    overview()


# --------------------------------------------------------------------------- shaft readability

def _bilinear(img, x, y):
    """img sampled at pixel-edge coordinates (x, y) (pixel i spans [i, i+1]); 0 outside."""
    h, w = img.shape
    x, y = np.asarray(x) - 0.5, np.asarray(y) - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    out = np.zeros(np.shape(x))
    for dx, dy, wgt in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        xi, yi = x0 + dx, y0 + dy
        ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
        out += np.where(ok, img[np.clip(yi, 0, h - 1), np.clip(xi, 0, w - 1)], 0.0) * wgt
    return out


def shaft_width(group, rec):
    """Rendered width of the bare spear shaft, at any angle: along the middle 80 % of the projected shaft
    axis (from the pose geometry), the spear's coverage (alpha x the raw mask's spear fraction) is
    integrated across the shaft, perpendicular to it, in 0.25 px steps. Only stations where the shaft stands
    clear against empty canvas count (no other geometry on the profile, closed at both ends). Returns
    {median width px, median profile peak alpha, stations} or None."""
    raw = HERE / "out" / "raw" / group
    a = np.asarray(Image.open(raw / rec["image"]).convert("RGBA"))[:, :, 3].astype(np.float64) / 255.0
    b = np.asarray(Image.open(raw / rec["raw_mask"]).convert("RGBA"))[:, :, 2].astype(np.float64) / 255.0
    cov, other = a * b, a * (1.0 - b)
    (xb, yb), (xt, yt) = rec["spear_shaft_axis_px"]
    d = np.array([xt - xb, yt - yb])
    length = float(np.hypot(*d))
    if length < 10:
        return None
    u = d / length
    n = np.array([-u[1], u[0]])
    ts = np.arange(-6.0, 6.0001, 0.25)
    widths, peaks = [], []
    for s in np.linspace(0.1, 0.9, 80):
        p = np.array([xb, yb]) + d * s
        qx, qy = p[0] + ts * n[0], p[1] + ts * n[1]
        c, o = _bilinear(cov, qx, qy), _bilinear(other, qx, qy)
        if o.max() > 0.02 or c[0] > 0.02 or c[-1] > 0.02 or c.max() < 0.2:
            continue
        widths.append(float(c.sum() * 0.25))
        nx, ny = np.clip(qx.astype(int), 0, a.shape[1] - 1), np.clip(qy.astype(int), 0, a.shape[0] - 1)
        peaks.append(float(cov[ny, nx].max()))
    if len(widths) < 5:
        return None
    return {"width_px": round(float(np.median(widths)), 2), "peak_alpha": round(float(np.median(peaks)), 2),
            "stations": len(widths)}


def shaft():
    cfg = json.loads((HERE / "sprite_config.json").read_text(encoding="utf-8"))
    scales = cfg["shaft_test"]["scales"]
    groups = [f"shaft/x{s:.2f}" for s in scales]
    loaded = {g: load_group(g) for g in groups}
    sheet = Sheet(1400)
    sheet.text("Hoplite sprites: shaft readability on the render copy, facings 1 and 5 "
               f"(x{scales[0]:.1f} before, x{scales[-1]:.1f} after), {loaded[groups[0]][0]['lighting']['preset']} lighting",
               F_TITLE, gap=6)
    geo = {}
    for g in groups:
        for name, rep in loaded[g][0]["readability"]["shafts"].items():
            if abs(rep["factor"] - loaded[g][0]["readability"]["shaft_scale"]) < 1e-9:
                geo.setdefault(name.split(".")[0], {})[g] = rep
    ppm = cfg["px_per_m"]
    for name, per in geo.items():
        b, a = per.get(groups[0]), per.get(groups[-1])
        if b and a:
            fit = ", ".join(f"{2 * r * ppm:.2f}" for r in a["unchanged_fittings_radius_m"])
            sheet.text(f"{name}: shaft width {b['width_px_before'][0]}-{b['width_px_before'][1]} px -> "
                       f"{a['width_px_after'][0]}-{a['width_px_after'][1]} px (diameter x ppm; radius "
                       f"{a['radius_m_before'][0] * 1000:.1f}-{a['radius_m_before'][1] * 1000:.1f} mm -> "
                       f"{a['radius_m_after'][0] * 1000:.1f}-{a['radius_m_after'][1] * 1000:.1f} mm). "
                       f"Unchanged fittings: {fit} px wide.", F_SMALL, fill=INK, gap=2)
    measured = {}
    for g in groups:
        man, recs = loaded[g]
        for k, r in recs.items():
            m = shaft_width(g, r)
            if m:
                measured.setdefault(k, {})[g] = m
    both = {k: per for k, per in measured.items() if len(per) == len(groups)}
    if both:
        med = {g: round(float(np.median([per[g]["width_px"] for per in both.values()])), 2) for g in groups}
        pk = {g: round(float(np.median([per[g]["peak_alpha"] for per in both.values()])), 2) for g in groups}
        sheet.text("Spear shaft as rendered (coverage integrated across the shaft where it stands clear), median over "
                   f"{len(both)} frames: " + ";  ".join(f"x{s:.1f} {med[g]:.2f} px wide, peak alpha {pk[g]:.2f}"
                                                      for s, g in zip(scales, groups)), F_SMALL, fill=INK, gap=2)
    for k, per in sorted(both.items()):
        sheet.text(f"    {k}: " + ";  ".join(
            f"x{s:.1f} {per[g]['width_px']:.2f} px (peak {per[g]['peak_alpha']:.2f}, {per[g]['stations']} stations)"
            for s, g in zip(scales, groups)), F_SMALL, fill=DIM, gap=1)
    sheet.text("", F_SMALL, gap=4)
    poses = []
    for block, phase, facings in cfg["shaft_test"]["frames"]:
        poses.append((block, phase))
    for scale in (1, 3):
        for f in (1, 5):
            boxes = {}
            for block, phase in poses:
                key = f"{block}_p{phase:02d}_f{f}"
                boxes[key] = union_box([loaded[g][1][key] for g in groups])
            for s, g in zip(scales, groups):
                recs = loaded[g][1]
                keys = [f"{block}_p{phase:02d}_f{f}" for block, phase in poses]
                cells = [cell(g, recs[k], boxes[k], PLAYER["red"], scale) for k in keys]
                sheet.row(f"facing {f} {carrier.FACING_NAMES[f]}\nshaft x{s:.1f}\n{scale}x", cells,
                          [f"{b} {p}" for b, p in poses] if s == scales[0] else None, gap=6, label_w=120)
    out = sheet.save(REVIEW / "shaft_test.png")
    (REVIEW / "shaft_measure.json").write_text(json.dumps({"geometric": geo, "measured": measured}, indent=1),
                                               encoding="utf-8")
    return out


def measure_groups(groups):
    """Body-only rim-shading light estimate of walk phase 0 in each group (lighting calibration)."""
    out = {}
    for g in groups:
        man, recs = load_group(g)
        est = {}
        for f in range(8):
            r = recs.get(f"walk_p00_f{f}")
            if r is None:
                continue
            raw = np.asarray(Image.open(HERE / "out" / "raw" / g / r["raw_mask"]).convert("RGBA"))
            est[f] = estimate_light(FRAMES / g / r["image"], (raw[..., 1] >= 64) | (raw[..., 2] >= 64))
        az = np.array([e["azimuthDeg"] for e in est.values() if e])
        w = np.array([e["rimModulation"] for e in est.values() if e])
        m, R = circ_mean(az, w)
        ratio = round(float(np.mean([e["rimModulation"] / e["interiorMean"] for e in est.values()
                                     if e and e["interiorMean"]])), 3)
        lum = round(float(np.mean([body_luminance(FRAMES / g / recs[f"walk_p00_f{f}"]["image"]) for f in est])), 1)
        out[g] = {"azimuth_deg": m, "resultant": R, "rim_over_interior": ratio, "body_luminance": lum}
        print(g, out[g])
    return out


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "blocks"
    if mode == "measure":
        measure_groups(sys.argv[2:])
    else:
        {"lighting": lighting, "blocks": blocks, "formation": formation, "shaft": shaft,
         "overview": overview}[mode]()
